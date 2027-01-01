#!/usr/bin/env python3
"""Generate the IEex prototype's offset translation tables.

    uv run --offline --with pyelftools python3 -I tools/ieex/gen_layout.py \
        PDB_X86 [OUT_DIR] [--helper DIR] [--linux ELF]

PDB_X86 is the MSVC x86 build's iwd2r.pdb (the layout laid against the
original exe; python3 -I tools/oracle.py emu 0x405E00 --build makes it).
OUT_DIR defaults to ieex/generated. Writes:

  layout_headers.inc   #include of every src header that defines a class
  layout_members.inc   per class: IEEX_CLASS(C, win32 size) then one
                       IEEX_MEMBER(C, member, "path", win32 offset, win32 size)
                       per data member, inherited ones flattened in with a
                       Base:: path, ordered by win32 offset

The classes are the ones IEex can reach: every game class IEexHelper's
engine_structs.h describes (--helper, default ~/.local/share/iwd2r/refs/
IEexHelper; its struct names only are read) plus the classes
docs/ieex/struct-offsets.tsv attributes Lua accesses to plus every class
derived from CGameObject, closed over base classes, embedded members, array elements and pointees. A pointer to a class
outside the set reads as an untyped view (logged).

ieex/layout_tables.cpp expands them with offsetof/sizeof/decltype, so the
host-side numbers are always this build's. Only the Win32 side comes from
here, and it is the same number docs/offsets/win32-vs-linux64.tsv records
(tools/offset_table.py reads the same PDB the same way).

--linux names a Linux build with DWARF (build/linux-gcc/iwd2r): members
the Linux build does not have (#if'd Win32 padding such as CDerivedStats'
m_pad_478) are left out, since the table must compile on every target.

Left out, and counted in the summary line: bitfields (offsetof cannot name
them), non-public members, members hidden by a more-derived one of the same
name or ambiguous between two bases (offsetof cannot qualify), and classes
whose header is not self-contained. Where a class of REALIGNED is laid out
a few bytes off the original in our Win32 build (its alignment padding),
the offset is the exe's, from the header's own `/* 0246 */` comment. The game classes are the classes and
structs src/*.h define, as for tools/offset_table.py.
"""
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'third_party'))
from ie_pdb2linux.msf import MsfFile          # noqa: E402
from ie_pdb2linux.tpi import TypeStream       # noqa: E402
from ie_pdb2linux import model as M           # noqa: E402

# Headers that are not self-contained or that the engine never includes on
# its own; their classes are left out (they are listed in the summary).
SKIP_HEADERS = set()


def game_classes():
    """{class: header basename} for every class/struct src/*.h defines at
    namespace scope (the first header wins)."""
    out = {}
    for h in sorted(glob.glob(os.path.join(ROOT, 'src', '*.h'))):
        with open(h, errors='replace') as f:
            text = f.read()
        for m in re.finditer(r'^(?:class|struct)\s+([A-Za-z_]\w*)\s*(?:final\s*)?(?::[^;{]*)?\{', text, re.M):
            out.setdefault(m.group(1), os.path.basename(h))
    return out


# Classes whose Win32 build pads where the exe does not: the members after
# the padding sit 2 to 0x2C bytes too far. IEex uses the exe's offsets.
# Not here: CScreenJournal, CScreenSinglePlayer, CScreenWorldMap and
# CUIControlButtonWorldMapWorldMap, where the comments and the layout differ
# by more than padding.
REALIGNED = re.compile(r'^(CBaldurChitin|CGameArea|CGameAnimationType.*|CScreen(Chapter|Keymaps|Load|Movies|Save|Spellbook|Start)'
                       r'|CUIControl(ButtonScrollBar|ButtonSpellbookSpell|Edit|Encumbrance|Label|Slider))$')


def header_offsets():
    """{class: {member: exe offset}} of the REALIGNED classes."""
    out = {}
    for h in sorted(glob.glob(os.path.join(ROOT, 'src', '*.h'))):
        cls = None
        with open(h, errors='replace') as f:
            for line in f:
                m = re.match(r'^(?:class|struct)\s+(\w+)[^;]*$', line)
                if m:
                    cls = m.group(1)
                m = re.match(r'\s+/\* ([0-9A-F]{4,5}) \*/\s+(?!virtual)[^()]*?\b(\w+)(?:\[[^\]]*\])*;', line)
                if m and cls and REALIGNED.match(cls):
                    out.setdefault(cls, {})[m.group(2)] = int(m.group(1), 16)
    return out


HEADER_OFFSETS = {}


def w32_size(t):
    if isinstance(t, M.Pointer):
        return 4
    if isinstance(t, M.Array):
        return t.win_bytes
    if isinstance(t, M.Enum):
        u = t.underlying
        return getattr(u, 'win_size', 4) or 4
    return getattr(t, 'win_size', None)


def flatten(u, seen=()):
    """[(path, leaf, offset, type, member)] own members after the bases',
    inherited ones prefixed Base::."""
    out = []
    for b in u.bases:
        if isinstance(b.type, M.Udt) and b.type.name not in seen and not b.virtual:
            for path, leaf, off, t, mem in flatten(b.type, seen + (u.name,)):
                out.append((b.type.name.replace(' ', '') + '::' + path, leaf, b.win_offset + off, t, mem))
    for m in u.members:
        out.append((m.name, m.name, HEADER_OFFSETS.get(u.name, {}).get(m.name, m.win_offset), m.type, m))
    return out


def linux_members(elf_path, names):
    """{class: set of member paths, Base:: prefixed} from the ELF's DWARF."""
    from elftools.elf.elffile import ELFFile
    lin = {}
    with open(elf_path, 'rb') as f:
        dw = ELFFile(f).get_dwarf_info()
        for cu in dw.iter_CUs():
            for die in cu.get_top_DIE().iter_children():
                if die.tag not in ('DW_TAG_class_type', 'DW_TAG_structure_type'):
                    continue
                a = die.attributes
                if 'DW_AT_declaration' in a or 'DW_AT_name' not in a:
                    continue
                # A template's instance (a CResHelper<CResItem, 1005> base)
                # goes by its name without spaces, as in the PDB.
                name = a['DW_AT_name'].value.decode(errors='replace').replace(' ', '')
                if name.split('<')[0] not in names or name in lin:
                    continue
                members, bases = [], []
                for c in die.iter_children():
                    ca = c.attributes
                    if c.tag == 'DW_TAG_member' and 'DW_AT_name' in ca and 'DW_AT_data_member_location' in ca:
                        members.append(ca['DW_AT_name'].value.decode(errors='replace'))
                    elif c.tag == 'DW_TAG_inheritance':
                        bt = c.get_DIE_from_attribute('DW_AT_type')
                        while bt.tag == 'DW_TAG_typedef':
                            bt = bt.get_DIE_from_attribute('DW_AT_type')
                        bn = bt.attributes.get('DW_AT_name')
                        if bn:
                            bases.append(bn.value.decode(errors='replace').replace(' ', ''))
                lin[name] = (members, bases)

    def flat(n, seen=()):
        if n not in lin:
            return set()
        ms, bs = lin[n]
        out = set(ms)
        for b in bs:
            if b not in seen:
                out |= {b + '::' + p for p in flat(b, seen + (n,))}
        return out
    return {n: flat(n) for n in lin}


def pointer_free(u, seen=()):
    """No vfptr, vbptr or pointer anywhere in the Win32 layout: such a class
    is byte-for-byte the same on every target whose sizeof agrees (checked at
    run time), so its non-public bytes can be read flat."""
    if u.name in seen or u.own_vfptr or u.has_vbptr or u.incomplete:
        return False
    for b in u.bases:
        if b.virtual or not isinstance(b.type, M.Udt) or not pointer_free(b.type, seen + (u.name,)):
            return False
    for m in u.members:
        t = m.type
        while isinstance(t, M.Array):
            t = t.elem
        if isinstance(t, M.Pointer):
            return False
        if isinstance(t, M.Udt) and not pointer_free(t, seen + (u.name,)):
            return False
    return True


def refs(u):
    out = set()
    for b in u.bases:
        if isinstance(b.type, M.Udt):
            out.add(b.type.name)
    for mem in u.members:
        t = mem.type
        while isinstance(t, M.Array):
            t = t.elem
        if isinstance(t, M.Pointer):
            t = t.target
        while isinstance(t, M.Array):
            t = t.elem
        if isinstance(t, M.Udt):
            out.add(t.name)
    return out


def game_objects(udt):
    """Every class derived from CGameObject: what the object array holds, and
    so what the Lua may get for an object id (each projectile has its own).
    And every creature animation (MEENLARG writes to each one's cells)."""
    out = {'CGameObject', 'CGameAnimationType'}
    while True:
        more = {n for n, u in udt.items() if n not in out
                and any(isinstance(b.type, M.Udt) and b.type.name in out for b in u.bases)}
        if not more:
            return out
        out |= more


def roots(helper):
    out = set()
    es = os.path.join(helper, 'IEexHelper', 'engine_structs.h')
    if os.path.isfile(es):
        out |= set(re.findall(r'^struct ([A-Za-z_]\w*)$', open(es, errors='replace').read(), re.M))
    so = os.path.join(ROOT, 'docs', 'ieex', 'struct-offsets.tsv')
    if os.path.isfile(so):
        out |= {line.split('\t')[0] for line in open(so) if not line.startswith('class\t')}
    return out


def main():
    args = sys.argv[1:]
    helper = os.path.join(os.path.expanduser('~'), '.local/share/iwd2r/refs/IEexHelper')
    linux = None
    if '--linux' in args:
        i = args.index('--linux')
        linux = args[i + 1]
        del args[i:i + 2]
    if '--helper' in args:
        i = args.index('--helper')
        helper = args[i + 1]
        del args[i:i + 2]
    if len(args) not in (1, 2):
        sys.exit(__doc__)
    pdb = args[0]
    out_dir = args[1] if len(args) == 2 else os.path.join(ROOT, 'ieex', 'generated')
    game = game_classes()
    HEADER_OFFSETS.update(header_offsets())
    with open(pdb, 'rb') as f:
        msf = MsfFile(f.read())
    model = M.Model(TypeStream(msf.stream(2)))
    udt = {}
    for u in model.udts:
        # The last one: an incremental link also keeps the older versions of
        # a class, with lower type indices (tools/offset_table.py).
        if u.name in game and not u.incomplete:
            udt[u.name] = u
    want, stack = set(), sorted(roots(helper) & set(udt))
    if not stack:
        sys.exit('gen_layout: no root classes (IEexHelper checkout or docs/ieex/struct-offsets.tsv)')
    stack.extend(sorted(game_objects(udt)))
    while stack:
        c = stack.pop()
        if c in want or c not in udt:
            continue
        want.add(c)
        stack.extend(refs(udt[c]))
    lin = linux_members(linux, set(udt) | {n for n in game if n not in udt}) if linux else None
    skipped = collections.Counter()
    classes = []
    for name in sorted(want):
        if lin is not None and name not in lin:
            skipped['class not in the Linux build'] += 1
            continue
        if game[name] in SKIP_HEADERS:
            skipped['class: header skipped'] += 1
            continue
        u = udt[name]
        flat = flatten(u)
        depth = {}
        leaf_count = collections.Counter(l for _, l, _, _, _ in flat)
        rows = []
        for path, leaf, off, t, mem in flat:
            if lin is not None and path not in lin[name]:
                skipped['not in the Linux build'] += 1
                continue
            if mem.bit_len is not None:
                skipped['bitfield'] += 1
                continue
            if mem.access not in ('public', None):
                skipped['non-public'] += 1
                continue
            if not re.match(r'^[A-Za-z_]\w*$', leaf):
                skipped['unnamed'] += 1
                continue
            if isinstance(t, M.Pointer) and t.ref:
                skipped['reference'] += 1
                continue
            if leaf_count[leaf] > 1:
                # keep only the most-derived declaration when it is unique
                own = [p for p, l, _, _, _ in flat if l == leaf and '::' not in p]
                if not (len(own) == 1 and '::' not in path):
                    skipped['hidden or ambiguous'] += 1
                    continue
            sz = w32_size(t)
            if sz is None:
                skipped['no size'] += 1
                continue
            rows.append((off, path, leaf, sz))
        rows.sort()
        if name in HEADER_OFFSETS:
            for a, b in zip(rows, rows[1:]):
                if a[0] + a[3] > b[0] and a[0] != b[0]:
                    print(f'gen_layout: {name}: {a[1]} (0x{a[0]:X}, 0x{a[3]:X} bytes) runs into {b[1]} at 0x{b[0]:X}')
        classes.append((name, u.win_size, rows, pointer_free(u)))
    os.makedirs(out_dir, exist_ok=True)
    headers = sorted({game[c] for c, _, _, _ in classes})
    with open(os.path.join(out_dir, 'layout_headers.inc'), 'w') as f:
        f.write('// Generated by tools/ieex/gen_layout.py; do not edit.\n')
        for h in headers:
            f.write(f'#include "{h}"\n')
    n = 0
    with open(os.path.join(out_dir, 'layout_members.inc'), 'w') as f:
        f.write('// Generated by tools/ieex/gen_layout.py from the Win32 PDB; do not edit.\n')
        f.write('// IEEX_CLASS(class, win32 size); IEEX_MEMBER(class, member, path, win32 offset, win32 size)\n')
        f.write('// for inherited members, IEEX_OWN(class, member, win32 offset, win32 size) for own ones;\n')
        f.write('// IEEX_FLAT_CLASS for classes with no pointer, vfptr or vbptr in the Win32 layout\n')
        for name, size, rows, flat in classes:
            f.write(f'IEEX_{"FLAT_" if flat else ""}CLASS({name}, 0x{size:X})\n')
            for off, path, leaf, sz in rows:
                f.write(f'IEEX_MEMBER({name}, {leaf}, "{path}", 0x{off:X}, 0x{sz:X})\n' if path != leaf else
                        f'IEEX_OWN({name}, {leaf}, 0x{off:X}, 0x{sz:X})\n')
                n += 1
            f.write(f'IEEX_CLASS_END({name})\n')
    print(f'gen_layout: {len(classes)} classes, {n} members; left out: '
          + ', '.join(f'{k} {v}' for k, v in sorted(skipped.items())))


if __name__ == '__main__':
    main()
