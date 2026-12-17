"""Win32 vs Linux x86-64 member offsets of the game classes.

    uv run --with pyelftools python3 -I tools/offset_table.py PDB_X86 LINUX_ELF [OUT_DIR]

PDB_X86 is the MSVC x86 build's iwd2r.pdb (the layout laid against the
original exe; the emu harness reads the same file); LINUX_ELF is
build/linux-gcc/iwd2r (built with debug info). OUT_DIR defaults to
docs/offsets. Writes:

  win32-vs-linux64.tsv          one row per member whose offset differs:
                                class, member (inherited members prefixed
                                Base::), Win32 offset, Linux64 offset, delta
  win32-vs-linux64-classes.json per class: both sizes, member count, moved
                                members, members present on one side only

The game classes are the classes and structs src/*.h define. Win32 offsets
are the ones MSVC stored in the PDB, read with the MSF/TPI reader vendored in
third_party/ie_pdb2linux (sad0/ie-pdb2linux, MIT); Linux offsets come from the
binary's DWARF. Members on the Win32 side only are MFC base-class fields that
compat/ replaces with its own; the vtable pointer DWARF lists is skipped.
"""

import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) not in (3, 4):
    sys.exit(__doc__)
pdb_path, elf_path = sys.argv[1:3]
out_dir = sys.argv[3] if len(sys.argv) == 4 else os.path.join(ROOT, 'docs', 'offsets')
src_dir = os.path.join(ROOT, 'src')
sys.path.insert(0, os.path.join(ROOT, 'third_party'))
from ie_pdb2linux.msf import MsfFile          # noqa: E402
from ie_pdb2linux.tpi import TypeStream       # noqa: E402
from ie_pdb2linux.model import Model, Udt     # noqa: E402
from elftools.elf.elffile import ELFFile      # noqa: E402

# -- the game classes: every class/struct a src/ header defines ----------------
game = set()
for h in glob.glob(os.path.join(src_dir, '*.h')):
    with open(h, errors='replace') as f:
        for m in re.finditer(r'^\s*(?:class|struct)\s+([A-Za-z_]\w*)\s*(?::[^;{]*)?\{',
                             f.read(), re.M):
            game.add(m.group(1))

# -- Win32 side: the offsets MSVC stored in the PDB ---------------------------
with open(pdb_path, 'rb') as f:
    msf = MsfFile(f.read())
model = Model(TypeStream(msf.stream(2)))
win_udt = {}
for u in model.udts:
    # An incremental link keeps every record a type ever had; the stale ones
    # have the lower type indices (tools/emu/layout.py), so the last wins.
    if u.name in game and not u.incomplete:
        win_udt[u.name] = u


def win_flat(u, seen=()):
    out = []
    for b in u.bases:
        if isinstance(b.type, Udt) and b.type.name not in seen:
            for n, o, s in win_flat(b.type, seen + (u.name,)):
                out.append((b.type.name.replace(' ', '') + '::' + n, b.win_offset + o, s))
    for m in u.members:
        sz = getattr(m.type, 'win_size', None)
        if sz is None and hasattr(m.type, 'win_bytes'):
            sz = m.type.win_bytes
        out.append((m.name, m.win_offset, sz))
    return out


# -- Linux side: DWARF of the Linux build -------------------------------------
lin = {}          # name -> (size, [(member, off, size)], [(basename, off)])
with open(elf_path, 'rb') as f:
    elf = ELFFile(f)
    dw = elf.get_dwarf_info()
    for cu in dw.iter_CUs():
        top = cu.get_top_DIE()
        for die in top.iter_children():
            if die.tag not in ('DW_TAG_class_type', 'DW_TAG_structure_type'):
                continue
            a = die.attributes
            if 'DW_AT_declaration' in a or 'DW_AT_name' not in a:
                continue
            name = a['DW_AT_name'].value.decode(errors='replace')
            if name not in game or name in lin:
                continue
            members, bases = [], []
            for c in die.iter_children():
                ca = c.attributes
                loc = ca.get('DW_AT_data_member_location')
                if loc is None or not isinstance(loc.value, int):
                    continue
                if c.tag == 'DW_TAG_member' and 'DW_AT_name' in ca:
                    t = c.get_DIE_from_attribute('DW_AT_type') if 'DW_AT_type' in ca else None
                    sz = None
                    while t is not None and sz is None:
                        if 'DW_AT_byte_size' in t.attributes:
                            sz = t.attributes['DW_AT_byte_size'].value
                        elif t.tag == 'DW_TAG_array_type':
                            break
                        elif 'DW_AT_type' in t.attributes:
                            t = t.get_DIE_from_attribute('DW_AT_type')
                        else:
                            break
                    members.append((ca['DW_AT_name'].value.decode(errors='replace'), loc.value, sz))
                elif c.tag == 'DW_TAG_inheritance':
                    bt = c.get_DIE_from_attribute('DW_AT_type')
                    while bt.tag == 'DW_TAG_typedef':
                        bt = bt.get_DIE_from_attribute('DW_AT_type')
                    bn = bt.attributes.get('DW_AT_name')
                    if bn:
                        bases.append((bn.value.decode(errors='replace'), loc.value))
            size = a['DW_AT_byte_size'].value if 'DW_AT_byte_size' in a else None
            lin[name] = (size, members, bases)


def lin_flat(name, seen=()):
    if name not in lin:
        return []
    _, members, bases = lin[name]
    out = []
    for bn, bo in bases:
        if bn not in seen:
            for n, o, s in lin_flat(bn, seen + (name,)):
                out.append((bn.replace(' ', '') + '::' + n, bo + o, s))
    out.extend(m for m in members if not m[0].startswith('_vptr'))
    return out


# -- join ---------------------------------------------------------------------
rows, per_class = [], {}
only_win, only_lin = collections.Counter(), collections.Counter()
for name in sorted(set(win_udt) & set(lin)):
    w = {n: (o, s) for n, o, s in win_flat(win_udt[name])}
    l = {n: (o, s) for n, o, s in lin_flat(name)}
    moved = 0
    for n in w:
        if n in l:
            wo, lo = w[n][0], l[n][0]
            if wo != lo:
                moved += 1
                rows.append((name, n, wo, lo, lo - wo))
        else:
            only_win[name] += 1
    for n in l:
        if n not in w:
            only_lin[name] += 1
    per_class[name] = dict(win32_size=win_udt[name].win_size, linux_size=lin[name][0],
                           members=len(w), moved=moved,
                           only_win32=only_win[name], only_linux=only_lin[name])

os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, 'win32-vs-linux64.tsv'), 'w') as f:
    f.write('class\tmember\twin32_off\tlinux64_off\tdelta\n')
    for r in rows:
        f.write('%s\t%s\t0x%X\t0x%X\t%+d\n' % r)
with open(os.path.join(out_dir, 'win32-vs-linux64-classes.json'), 'w') as f:
    json.dump(per_class, f, indent=1, sort_keys=True)

same = sum(1 for c in per_class.values() if c['moved'] == 0 and c['only_win32'] == 0
           and c['only_linux'] == 0)
print('game classes in src headers: %d; in Win32 PDB: %d; in Linux DWARF: %d; compared: %d'
      % (len(game), len(win_udt), len(lin), len(per_class)))
print('classes with identical member offsets: %d; with moved members: %d'
      % (same, sum(1 for c in per_class.values() if c['moved'])))
print('members moved: %d' % len(rows))
print('classes with members only on one side (compat/platform #ifdefs): %d'
      % sum(1 for c in per_class.values() if c['only_win32'] or c['only_linux']))
top = sorted(per_class.items(), key=lambda kv: -kv[1]['moved'])[:15]
for n, c in top:
    print('  %-40s moved %4d of %4d  size win32 %s linux %s' % (
        n, c['moved'], c['members'], hex(c['win32_size'] or 0), hex(c['linux_size'] or 0)))
