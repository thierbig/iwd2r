"""A made-up world for engine functions: every object a function reaches exists.

The hand-written cases plant the few fields a body reads.  The screens reach
through ten objects before they do anything, so this fixture turns it round:
the class headers and the build's PDB say what every member is, and the world
makes any object the moment it is touched, on both sides from the same draw.

  objects   A pointer member of type T* leads to a new T.  Each object has a
            name made of its path (`this`, `game.m_pX`, `GetPanel#0`), and its
            content is drawn from (seed, name, member), so both sides see the
            same values each at its own member offsets (exe: the header
            comments; ours: the PDB, joined by layout.field_map).
  callees   Every function the original's body calls that our source labels
            (`// 0xADDR`) is stubbed on both sides under that name: arguments
            are recorded by the declared types (a BYTE as a byte, a CString by
            its text, a pointer by the name of the object), the result and the
            out parameters are drawn from (seed, name, how-manyth call).
            Whatever only our side calls (accessors the original inlines) runs
            for real.  Virtual calls go through a made-up vtable and are
            recorded with the class and slot.
  library   CString, new and delete work for real (lib_model); the Win32
            rectangle calls are modelled here.
  compared  the calls in order, the return value, and the last value of every
            byte the function changed in any object, each named by object and
            EXE offset, pointers by what they point at.  Static data that our
            source labels is compared by name, at every call and at the end.

A case is a table: `CASE = world.case(0x5E6950, 210, 'CScreenCharacter',
'CScreenCharacter::CheckDropEquipment')` plus SETS of {'seed': n, 'set':
{'this.m_x': 3, 'GetPanel#0.ret': 0, 'arg0': 7}}.  A `set` entry replaces one
draw: a member by path, a stub's result `Name#k.ret`, an argument `argN`.
`real` names callees that run for real on both sides (one of the sides has
them inline), `skip` callees left out of the stream, `pure` lookups one side repeats (the same
question has the same answer, and the calls are not recorded),
`range` bounds draws ({'FindItemPersonal#\\d+.ret$': (-1, 20)}),
`low` parameters ('CGameSprite::FeedBack:1') of which the original reads one word.
With `slot` in the table a
set may name a class (`'cls': 'CUIControlButtonX'`): both sides then run what
that class's vtable holds in the slot (see overrider).

With `--steer N` the search follows where each compared number came from and
aims N more sets at the branches never turned (steer.py).

`python tools/emu/world.py 0xADDR` (run by the emulation venv) looks for sets:
it tries seeds, changes the members the body read, keeps what reaches new code
of the original, and prints every set that differs.
"""
import ctypes
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / 'src'

OBJ_LO, OBJ_STEP, OBJ_MAX = 0x20000000, 0x10000, 0x4000
VT_LO, VT_SZ = 0x68000000, 0x00200000       # vtables; each slot points at itself + VT_CODE
VT_CODE = 0x01000000
IAT_LO = 0x6A000000
STR_LO = 0x15000000
RECT = 'CRect CPoint CSize RECT POINT SIZE'.split()
BYTES1 = {'BYTE', 'BOOLEAN', 'CHAR', 'char', 'bool', 'unsigned char', 'signed char', 'UCHAR'}
BYTES2 = {'SHORT', 'WORD', 'short', 'unsigned short', 'USHORT'}
STD_LIST = re.compile(r'(?:const )?std::list<\s*([\w:]+ ?\*)\s*>')
POD = {'CPoint': 8, 'CSize': 8, 'POINT': 8, 'SIZE': 8, 'CRect': 16, 'RECT': 16}
SCALARS = BYTES1 | BYTES2 | set('int INT UINT DWORD LONG ULONG BOOL STRREF unsigned COLORREF'.split()) | \
    {'unsigned int', 'unsigned long', 'long'}
VECTOR = re.compile(r'std::vector<(\w+)>$')
LISTS = re.compile(r'(?!.*\*$)(C(TypedPtr)?List<|CObList$|CPtrList$|CStringList$)')
PTR_ARRAY = re.compile(r'CTypedPtrArray<\s*\w+\s*,\s*(\w+)\s*\*\s*>$')
STRPTR = {'LPCSTR', 'LPCTSTR', 'LPSTR', 'LPTSTR'}
WIN32_POP = {'enterCriticalSection': 1}

_CACHE = {}


def memo(fn):
    def wrap(*a):
        key = (fn.__name__, a)
        if key not in _CACHE:
            _CACHE[key] = fn(*a)
        return _CACHE[key]
    return wrap


# ------------------------------------------------------------- declarations

@memo
def headers():
    import layout
    if not hasattr(layout.load_pdb_types, 'kept'):       # one parse per process
        load, kept = layout.load_pdb_types, {}

        def once(pdb, verbose=False):
            if str(pdb) not in kept:
                kept[str(pdb)] = load(pdb, verbose=verbose)
            return kept[str(pdb)]
        once.kept = kept
        layout.load_pdb_types = once
    texts = layout.header_index(SRC)
    for rec in texts.values():
        for _o, t, _n, _d in rec['members']:
            base = t.replace('const ', '').strip()
            if LISTS.match(base):
                layout.HEADER_BUILTIN[base] = 0x1C
    layout.HEADER_BUILTIN.setdefault('COLORREF', 4)
    # laid out by its constructor 0x793E15; the header gives no offsets
    texts['CUIControlEditConnectionWithDefault']['members'] = [(0x8A2, 'BYTE', 'm_nField', [])]   # 0x604918
    texts['CUIControlEditMultiLine']['members'].append((0x884, 'int', 'field_884', []))      # a gap
    texts['CTlkTable']['members'] = [(0x38, 'CCriticalSection', 'field_38', []),
                                     (0x58, 'unsigned char', 'field_58', []),
                                     (0x5A, 'CTlkFileOverride', 'm_override', [])]
    # the members of the CResHelper template, which the header parser skips
    for cls, res, at in (('CItem', 'CResItem*', 4), ('CSpell', 'CResSpell*', 4), ('CVidCell', 'CResCell*', 0xA4),
                         ('CVidMosaic', 'CResMosaic*', 0xA0), ('CVidBitmap', 'CResBitmap*', 0xA0)):
        texts[cls]['members'] = [(at, 'BOOL', 'bLoading', []), (at + 4, res, 'pRes', []),
                                 (at + 8, 'CResRef', 'cResRef', [])] + list(texts[cls]['members'])
    # C2DArray : CResHelper<CResText, 1012>; the exe reads its cResRef at +8
    # (0x622016: lea ecx,[eax+0x132] with m_tSubRace at CScreenCreateChar+0x12A)
    texts['C2DArray']['members'] = [(8, 'CResRef', 'cResRef', [])] + list(texts['C2DArray']['members'])
    # its header gives the offsets in CGameSprite
    texts['CGameSpriteLastUpdate']['members'] = [(o - 0x7432 if o >= 0x7432 else o, *m) for o, *m in
                                                 texts['CGameSpriteLastUpdate']['members']]
    layout.HEADER_BUILTIN.setdefault('CRITICAL_SECTION', 24)
    layout.HEADER_BUILTIN.setdefault('RESREF', 8)
    return texts


@memo
def exe_flat(cls):
    import layout
    texts = headers()
    if cls not in texts:
        return []
    types = layout._exe_member_types(texts, cls, lambda _m: None)
    out = []
    line, effect = [cls], ()
    while line and line[-1] in texts and texts[line[-1]]['bases']:
        line.append(texts[line[-1]]['bases'][0])
    if 'CGameEffect' in line:
        effect = {m[2] for m in texts['CGameEffectBase']['members']}
    if 'CVidCell' in line:                     # a base without a vtable, behind the one of CVidCell
        effect = {m[2] for m in texts['CVidImage']['members']}
    for n, o, s in layout._exe_flat(texts, cls, lambda _m: None):
        typ, dims = types.get(n, ('', []))
        one = layout._exe_sizeof(typ, [], texts.get, lambda _m: None, '') if typ and not dims else None
        if one and s and s // one >= (8 if one == 1 else 2) and not VECTOR.match(typ):
            dims = [str(s // one)]             # an array whose length is a named constant
        unit = layout._exe_sizeof(typ, [], texts.get, lambda _m: None, '') if len(dims) == 1 and s else None
        if unit and int(dims[0]) * unit > s:
            dims = [str(s // unit)]            # ours is longer than the original's
        if not s:                              # the last member
            s = 8 if typ == 'CResRef' else 4 if typ == 'CString' else one or 0
        if one == 4 and s in (1, 2) and typ in ('int', 'INT', 'BOOL', 'LONG', 'DWORD'):
            typ = 'BYTE' if s == 1 else 'SHORT'  # the next member's offset says how wide it is
        if n in effect:
            o += 4                             # its header counts from the end of CGameEffect's vtable pointer
        out.append((n, o, s, typ, dims))
    return out


@memo
def is_virtual(cls):
    rec = headers().get(cls)
    return bool(rec) and (rec['virtual'] or any(is_virtual(b) for b in rec['bases']))


@memo
def class_size(cls):
    flat = exe_flat(cls)
    return max([o + (s or 4) for _n, o, s, _t, _d in flat] or [4]) + 3 & ~3


@memo
def join(cls, pdb):
    """{exe byte: our byte} of one class: members by name, nested classes and
    the elements of arrays each by their own layouts."""
    if cls == 'CVidCell':                      # the header counts its base without the vtable; both sides agree
        return {i: i for i in range(0xDA)}
    import layout
    texts, table = headers(), layout.load_pdb_types(pdb)
    if cls not in texts or cls not in table['classes']:
        return {}
    out = {}
    if is_virtual(cls):
        out.update({i: i for i in range(4)})
    ti = table['classes'][cls]
    ours = {n: (o, s) for n, o, s in layout._our_flat(table, cls, lambda _m: None, ti=ti)}
    own = {n for _o, _t, n, _d in texts[cls]['members']}
    flat = exe_flat(cls)
    for name, off, size, typ, dims in [f for f in flat if f[0] in own] + [f for f in flat if f[0] not in own]:
        if name not in ours:
            continue
        at, osize = ours[name]
        typ = re.sub(r'\b(const|enum|struct|class)\s+', '', typ or '').strip()
        if VECTOR.match(typ):                  # VC6 keeps an allocator dword in front
            out.update({off + i: at + i for i in range(4)})          # its address only
            out.update({off + 4 + i: at + i for i in range(12)})
            continue
        n = 1
        for d in dims:
            n *= int(d)
        unit = layout._exe_sizeof(typ, [], texts.get, lambda _m: None, '') if typ else None
        if typ in texts and not exe_flat(typ):
            unit = None                        # a class whose members carry no offsets
        unit = unit or max((size or osize or 4) // n, 1)
        ounit = max((osize or unit * n) // n, 1)
        sub = join(typ, pdb) if typ in texts and typ not in POD and typ != 'CResRef' else {}
        for i in range(n):
            if sub:
                for e, o in sub.items():
                    if e < unit and o < ounit:
                        out.setdefault(off + i * unit + e, at + i * ounit + o)
            else:
                for e in range(min(unit, ounit)):
                    out.setdefault(off + i * unit + e, at + i * ounit + e)
    return out


@memo
def field_maps(cls, pdb):
    """({exe byte: our byte}, back, our size, back for addresses)."""
    import layout
    fwd = dict(join(cls, pdb))
    if not fwd:
        return None
    table = layout.load_pdb_types(pdb)
    size = max(table['types'][str(table['classes'][cls])]['sizeof'] or 0, max(fwd.values()) + 1)
    back, names = {}, {}
    for e, o in fwd.items():
        back[o] = e
        names.setdefault(o, e)
    delta, top = 0, class_size(cls)            # bytes between the members: as the member before
    for o in range(size):
        if o in back:
            delta = back[o] - o
        elif 0 <= o + delta < top and o + delta not in fwd:
            back[o] = o + delta
            fwd[o + delta] = o
            names.setdefault(o, o + delta)
    return fwd, back, size, names


def leaves(cls, base=0, path='', depth=0):
    """[(offset, size, type, path)] of a class down to scalars and pointers."""
    import layout
    out = []
    for name, off, size, typ, dims in exe_flat(cls):
        typ = re.sub(r'\b(const|enum|struct|class)\s+', '', typ or '').strip()
        if name.startswith('m_pad_'):
            continue
        if VECTOR.match(typ):
            out.append((base + off, 16, typ, path + name))
            continue
        n = 1
        for d in dims:
            n *= int(d)
        unit = layout._exe_sizeof(typ, [], headers().get, lambda _m: None, '') if typ else None
        if not unit:
            unit = (size or 4) // n or 1
        for i in range(n):
            at, sub = base + off + i * unit, path + name + (f'[{i}]' if dims else '')
            if typ in headers() and typ not in POD and typ != 'CResRef' and depth < 6 \
                    and exe_flat(typ):
                out += [(o, s, t, p) for o, s, t, p in leaves(typ, at, sub + '.', depth + 1)
                        if o + s <= at + unit]
            else:
                out.append((at, unit, typ, sub))
    return out


leaves_of = memo(leaves)


@memo
def leaf_at(cls, off):
    return next(((o, n, t, path) for o, n, t, path in leaves_of(cls) if o <= off < o + n), None)


@memo
def tables_of(cls):
    """[(offset, class)] of the members that carry a vtable of their own."""
    import layout
    out = []
    for _name, off, size, typ, dims in exe_flat(cls):
        typ = re.sub(r'\b(const|enum|struct|class)\s+', '', typ or '').strip()
        if typ not in headers() or typ in POD or typ == 'CResRef' or not exe_flat(typ) \
                or VECTOR.match(typ) or LISTS.match(typ) or PTR_ARRAY.match(typ):
            continue
        n = 1
        for d in dims:
            n *= int(d)
        unit = layout._exe_sizeof(typ, [], headers().get, lambda _m: None, '') or (size or 4) // n
        for i in range(n):
            out += [(off + i * unit, typ)] * is_virtual(typ)
            out += [(off + i * unit + o, t) for o, t in tables_of(typ)]
    return out


class Sig:
    __slots__ = ('addr', 'name', 'cls', 'ret', 'params', 'thiscall', 'ours', 'pop', 'static')

    def __repr__(self):
        return f'{self.ret} {self.name}({", ".join(self.params)})'


def split_args(text):
    out, depth, cur = [], 0, ''
    for c in text:
        depth += (c in '(<[') - (c in ')>]')
        if c == ',' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += c
    return [p.strip() for p in out + [cur] if p.strip() and p.strip() != 'void']


def param_type(text):
    """'const CResRef& r' -> 'const CResRef&'; 'BYTE* a' -> 'BYTE*'."""
    text = re.sub(r'\s*=.*$', '', re.sub(r'/\*.*?\*/', '', text)).strip()
    arr = re.search(r'\[\d*\]$', text)
    text = re.sub(r'\[\d*\]$', '', text)
    m = re.match(r'(.*?[\s*&])([A-Za-z_]\w*)$', text)
    if m and m[1].strip() not in ('unsigned', 'const', 'signed', 'struct', 'long'):
        text = m[1]
    text = re.sub(r'\s+([*&])', r'\1', text.strip())
    return text + ('*' if arr else '')


_DEF = re.compile(r'^(?P<ret>[\w:<>,&*\s]*?)\s*\b(?P<name>(?:\w+(?:<[^>]*>)?::)*(?:~?\w+|operator\s*\S+))\s*'
                  r'\((?P<args>.*)\)\s*(?:const)?\s*(?::.*)?$', re.S)


@memo
def labelled(sub=False):
    """{exe address: Sig} of every `// 0xADDR` definition under src/.

    With `sub` also the labels one level down (src/music, src/render) and the
    top-level headers, and there indented labels count too (a few functions
    live as declarations in headers, e.g. C2DArray::GetDefault).  search()
    consults that tier only for a row address that has no top-level label,
    so the stub set of every other case stays what it was.
    """
    out = {}
    paths = sorted(SRC.glob('*.cpp')) + sorted(SRC.glob('*.h'))
    if sub:
        paths += sorted(SRC.glob('*.h')) + sorted(SRC.glob('*/*.cpp')) + sorted(SRC.glob('*/*.h'))
    pat = re.compile(r'\s*// 0x([0-9A-Fa-f]{6})') if sub else re.compile(r'// 0x([0-9A-Fa-f]{6})')
    for path in paths:
        lines = path.read_text(errors='replace').split('\n')
        cls = ''
        for i, line in enumerate(lines):
            c = re.match(r'(?:class|struct)\s+(\w+)', line)
            if c:
                cls = c[1] + '::'
            m = pat.fullmatch(line.rstrip())
            if not m:
                continue
            text, k = '', i + 1
            while k < len(lines) and k < i + 30:
                s = lines[k].strip()
                k += 1
                if not text and (s.startswith('//') or not s):
                    continue
                s = re.sub(r'//.*$', '', s)
                if s.startswith('{') or s.startswith(':'):
                    break
                text += ' ' + s
                if s.endswith(';') or '{' in s:
                    text = text.split('{')[0].rstrip('; ')
                    break
            d = _DEF.match(text.strip())
            if not d:
                continue
            sig = Sig()
            sig.addr, sig.name = int(m[1], 16), d['name'].strip()
            if sub and '::' not in sig.name and cls:
                sig.name = cls + sig.name      # header decls carry no class prefix
            if sig.addr >= 0x847000:
                continue                       # data, see statics()
            sig.static = 'static' in d['ret'].split()
            sig.ret = re.sub(r'\b(static|inline|virtual|const)\b', '', d['ret']).strip()
            sig.ret = re.sub(r'\s+([*&])', r'\1', sig.ret)
            sig.params = [param_type(p) for p in split_args(d['args'])]
            sig.cls = sig.name.rpartition('::')[0]
            sig.ours, sig.pop, sig.thiscall = None, None, bool(sig.cls)
            out.setdefault(sig.addr, sig)
    return out


@memo
def statics(map_path):
    """[(type, text, exe address, our address)] of the labelled static
    CResRef and CString objects, whose constructors never ran here."""
    pub, out = {}, []
    for dec, rva in _publics(map_path).items():
        m = re.match(r'\?(\w+)@(\w+)@@2', dec)
        if m:
            pub[f'{m[2]}::{m[1]}'] = 0x400000 + rva
    for path in sorted(SRC.glob('*.cpp')):
        for at, typ, name, text in re.findall(
                r'^// 0x([0-9A-F]{6})\n(?:const )?(CResRef|CString) (\w+::\w+)\("(.*?)"\);',
                path.read_text(errors='replace'), re.M):
            if name in pub:
                out.append((typ, text.encode().decode('unicode_escape').encode('latin-1'),
                            int(at, 16), pub[name]))
        for at, name, *r in re.findall(
                r'^// 0x([0-9A-F]{6})\n(?:const )?(?:CRect|CSize|CPoint) (\w+::\w+)\((\d+), (\d+)(?:, (\d+), (\d+))?\);',
                path.read_text(errors='replace'), re.M):
            if name in pub:
                out.append(('CRect', struct.pack('<%di' % len(list(filter(None, r))), *map(int, filter(None, r))), int(at, 16), pub[name]))
    return out


@memo
def data_labels(map_path):
    """({exe address: (name, size)}, {our address: the same}) of the labelled
    data that code can write."""
    unit = {**{t: 1 for t in BYTES1}, **{t: 2 for t in BYTES2}, **POD, 'CResRef': 8, 'double': 8}
    pub, exe, ours = {}, {}, {}
    for dec, rva in re.findall(r'^ [0-9a-f]{4}:[0-9a-f]{8}\s+(\?\w+@\S*)\s+([0-9a-f]{8})', Path(map_path).read_text(errors='replace'), re.M):
        m = re.match(r'\?(\w+)@(?:(\w+)@)?@[0-3]', dec)
        if m:                                  # one per source file that has its own copy
            pub.setdefault(f'{m[2]}::{m[1]}' if m[2] else m[1], []).append(int(rva, 16))
    for path in sorted(SRC.glob('*.cpp')):
        for at, typ, name, dims in re.findall(
                r'^// 0x(8[4-9A-F][0-9A-F]{4})\n(?:static )?((?!const|static|return)[\w ]+?[ *]+)(\w+(?:::\w+)?)'
                r'((?:\[\w+\])*)(?:;| = |\()', path.read_text(errors='replace'), re.M):
            n = 1
            for d in re.findall(r'\[(\w+)\]', dims):
                n *= int(d, 0) if d[0].isdigit() else 1
            if name in pub:
                row = (name, unit.get(typ.strip(), 4) * n)
                exe[int(at, 16)] = row
                ours.update({va: row for va in pub[name]})
    return exe, ours


@memo
def demangled(map_path):
    """{decorated: (address, undecorated)} of the functions in our map."""
    st = os.stat(map_path)
    base = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    cache = Path(base) / 'iwd2r' / 'emu' / f'undname2-{st.st_size}-{int(st.st_mtime)}.json'
    if cache.exists():
        return json.loads(cache.read_text())
    import truth
    publics = truth.parse_map(Path(map_path).read_text(errors='replace'))
    names = [n for n in publics if n.startswith('?')]
    text = subprocess.run(['llvm-undname-18', '--no-access-specifier', '--no-member-type'],
                          input='\n'.join(names) + '\n', capture_output=True, text=True).stdout
    out = {}
    for block in text.split('\n\n'):
        two = block.strip().split('\n')
        if len(two) >= 2 and two[0] in publics:
            out[two[0]] = [0x400000 + publics[two[0]], two[1]]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.with_suffix(f'.{os.getpid()}').write_text(json.dumps(out))
    cache.with_suffix(f'.{os.getpid()}').replace(cache)
    return out


def _canon(t):
    t = re.sub(r'\b(const|class|struct|enum|union|volatile)\b', '', t)
    t = re.sub(r'\s+', ' ', t).replace(' *', '*').replace(' &', '&').strip()
    known = {'BYTE': 'unsigned char', 'BOOLEAN': 'unsigned char', 'CHAR': 'char', 'WORD': 'unsigned short',
             'SHORT': 'short', 'BOOL': 'int', 'INT': 'int', 'LONG': 'long', 'DWORD': 'unsigned int',
             'UINT': 'unsigned int', 'STRREF': 'unsigned int', 'PLAYER_ID': 'unsigned int', 'ULONG': 'unsigned long',
             'LPCSTR': 'char*', 'LPCTSTR': 'char*', 'LPSTR': 'char*', 'COLORREF': 'unsigned int',
             'unsigned long': 'unsigned int', 'long': 'int'}
    stem, tail = re.match(r'([^*&]*)([*&]*)$', t).groups() if re.match(r'([^*&]*)([*&]*)$', t) else (t, '')
    stem = stem.strip()
    for _ in range(2):
        stem = known.get(stem, stem)
        m = re.match(r'(.*?)([*&]+)$', stem)
        if m:
            stem, tail = m[1], m[2] + tail
    return stem + tail


@memo
def our_functions(map_path):
    """{friendly name: [(address, [canonical parameters], thiscall, decorated)]}."""
    out = {}
    for dec, (addr, text) in demangled(map_path).items():
        m = re.match(r'^(.*?)(__(?:thiscall|cdecl|stdcall|fastcall))\s+(.*?)\((.*)\)(?: const)?(?: \w+)*$', text)
        if m:
            out.setdefault(m[3].replace(' ', ''), []).append(
                (addr, [_canon(p) for p in split_args(m[4])], m[2] == '__thiscall', dec, m[1].strip()))
    return out


def stack_dwords(t):
    if t.endswith(('*', '&')) or t in STRPTR:
        return 1
    if t in POD:
        return POD[t] // 4
    if t in ('CResRef', 'double', '__int64', 'ULONGLONG', 'LONGLONG'):
        return 2
    if t == 'CString':
        return 1
    if t in headers() and exe_flat(t):
        return -(-class_size(t) // 4)
    return 1


@memo
def exe_code(path):
    import capstone
    from machine import PeImage
    pe = PeImage(Path(path))
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = False

    def read(va, n):
        try:
            off = pe.foff(va - 0x400000)
        except ValueError:
            return b''
        return pe.data[off:off + n]
    return md, read


@memo
def ret_pop(path, va):
    """N of the first `ret N` met going through the function from the top."""
    md, read = exe_code(path)
    ins = None
    for ins in md.disasm(read(va, 0x6000), va):
        if ins.mnemonic == 'ret':
            return int(ins.op_str or '0', 16)
        if ins.mnemonic == 'jmp' and ins.address == va:
            return ret_pop(path, int(ins.op_str, 16))
    # a jump table stops the sweep: go on behind it
    va = (ins.address + ins.size + 1) if ins else va + 1
    return ret_pop(path, va) if len(_CACHE) < 10 ** 6 else 0


@memo
def signatures(exe_path, map_path, sub=False):
    """labelled() with our address and the bytes the callee pops filled in."""
    ours, out = our_functions(map_path), {}
    for addr, sig in labelled(sub).items():
        cands = ours.get(sig.name.replace(' ', '')) or ours.get(sig.name + 'A') or []
        if len(cands) > 1:
            want = [_canon(p) for p in sig.params]
            exact = [c for c in cands if c[1] == want]
            cands = exact or [c for c in cands if len(c[1]) == len(want)] or cands
        if len(cands) == 1 or (cands and len({c[0] for c in cands}) == 1):
            sig.ours, _p, sig.thiscall = cands[0][:3]
            if not sig.ret and sig.cls.split('::')[-1] != sig.name.split('::')[-1].lstrip('~'):
                sig.ret = 'void'
        out[addr] = sig
    return out


@memo
def vt_image():
    return struct.pack('<%dI' % (VT_SZ // 4), *range(VT_LO + VT_CODE, VT_LO + VT_CODE + VT_SZ, 4))


# ------------------------------------------------------------------ the draw

def draw(seed, *key):
    """A deterministic 64-bit number for one thing in one world."""
    return int.from_bytes(hashlib.blake2b(repr((seed,) + key).encode(), digest_size=8).digest(), 'little')


NAMED_LISTS = {'CGameButtonList': 'CTypedPtrList<CPtrList, CButtonData*>',
               'CPersistantEffectList': 'CTypedPtrList<CPtrList, CPersistantEffect*>',
               'CWorldMapList': 'CList<DWORD, DWORD>'}
NUMBERS = [b'0', b'1', b'2', b'3', b'5', b'8', b'12', b'-1', b'****']
TEXTS = [b'', b'A', b'Potion', b'default', b'00TEST01', b'NONE']


class Registry:
    """Names to addresses, for the whole process: the same object has the same
    address in every set, so drawn contents can be kept."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.index, self.labels = {}, []
        self.vts, self.vt_names = {}, []
        self.texts, self.blob = {}, bytearray()
        self.contents = {}

    def place(self, label):
        k = self.index.get(label)
        if k is None:
            k = self.index[label] = len(self.labels)
            assert k < OBJ_MAX, 'world: too many objects'
            self.labels.append(label)
        return OBJ_LO + OBJ_STEP * k + 0x100

    def vtable(self, typ):
        if typ not in self.vts:
            self.vts[typ] = len(self.vt_names)
            self.vt_names.append(typ)
            assert len(self.vt_names) < VT_SZ >> 12
        return VT_LO + 0x1000 * self.vts[typ]

    def text(self, text):
        if text not in self.texts:
            at = (len(self.blob) + 7) & ~7
            self.blob += b'\0' * (at - len(self.blob)) + struct.pack('<3i', 1, len(text), len(text)) + text + b'\0'
            self.texts[text] = STR_LO + at + 12
        return self.texts[text]


REG = Registry()


class Shared:
    """What both sides of one set agree on: names, types, choices."""

    def __init__(self, inp, dictionary):
        if len(REG.labels) > OBJ_MAX // 4 or len(REG.contents) > 6000:
            REG.reset()
        self.inp, self.dict = inp, dictionary
        self.set = inp.get('set') or {}
        self.types = {}                        # label -> type, of everything placed
        self.placed = None                     # while an object is drawn: what it placed
        self.fix = {}                          # label.offset -> type of a pointer found by use
        self.ranges = ()

    written = property(lambda self: self.__dict__.setdefault('_written', set()))
    wrote = property(lambda self: self.__dict__.setdefault('_wrote', set()))

    ids = property(lambda self: self.__dict__.setdefault('_ids', {}))
    nodes = property(lambda self: self.__dict__.setdefault('_nodes', set()))

    def place(self, label, typ=''):
        typ = NAMED_LISTS.get(typ, typ)
        if not self.types.get(label):
            self.types[label] = typ
        if self.placed is not None:
            self.placed.append((label, typ))
        return REG.place(label)

    def object(self, k):
        """(label, type, address) of the k-th object of the registry, or None."""
        if k < len(REG.labels) and REG.labels[k] in self.types:
            return REG.labels[k], self.types[REG.labels[k]], OBJ_LO + OBJ_STEP * k + 0x100
        return None

    def mine(self, label, table):
        return tuple(sorted((k, repr(v)) for k, v in table.items() if k.startswith(label)))

    def number(self, key, size=4, boolean=False):
        if key in self.set:
            v = self.set[key]
            if isinstance(v, int):
                return v
        r = draw(self.inp.get('seed', 0), key)
        for rx, values in self.ranges:         # the case's own bounds: a slot number, a type
            if re.search(rx, key):
                _NOW.setdefault('ranged', set()).add(rx)
                return values[r % len(values)]
        pick, val = r % 100, r >> 16
        if boolean:
            return pick % 2
        if key.endswith(('.rows.count', '.type.count')):        # of a 2DA or a store a function makes for itself
            return 0
        if key.endswith('.field_142'):         # a scroll bar's travel, which it divides by
            return 1 + val % 12
        if key.endswith('.field_144') or ROW.search(key):
            return val % 12
        if pick < 30:
            return 0
        if pick < 50:
            return 1
        if pick < 58:
            return 0xFFFFFFFF
        if pick < 75 or not self.dict:
            return val % 12
        if pick < 95:
            return self.dict[val % len(self.dict)]
        return val % 0x7F

    def text(self, key):
        if isinstance(self.set.get(key), bytes):
            return self.set[key]
        r = draw(self.inp.get('seed', 0), key)
        return TEXTS[r % len(TEXTS)]


class World:
    def __init__(self, m, case, side, pe, pdb, map_path, exe_path, shared):
        import lib_model
        self.m, self.side, self.pdb, self.sh, self.case = m, side, pdb, shared, case
        self.made, self.log, self.count = {}, {}, {}
        self.asked, self.last_pure, self.texts, self.arg_names = {}, None, {}, {}      # for steer.py
        self.reads, self.globals, self.freed, self.nameless, self.first = [], [], set(), set(), {}
        self.pe = pe
        self.sigs = signatures(exe_path, map_path)
        if self.case['exe'] not in self.sigs:      # a sub-tier row (see labelled(sub))
            self.sigs = {**self.sigs, **signatures(exe_path, map_path, True)}
        self.exe_path = exe_path
        uc = m.uc
        uc.mem_map(VT_LO, VT_SZ)
        uc.mem_write(VT_LO, vt_image())
        uc.mem_map(VT_LO + VT_CODE, VT_SZ)
        uc.mem_map(STR_LO, 0x100000)
        uc.mem_write(STR_LO, bytes(REG.blob))
        self.have = len(REG.blob)
        self.vt_ready = set()
        world = self

        class Lib(lib_model.Lib):
            def s_ctor(lib, _m, a):            # the cell's object may not exist yet
                world.store(a[0], 4, lib.empty)
                return a[0], None

            def put(lib, cell, text, alloc=None):
                ptr = lib.new_chars(text, alloc)
                world.store(cell, 4, ptr)

            def get(lib, cell):
                return world.chars(lib.u32(cell))

            def u32(lib, addr):
                world.touch(addr)
                if not 0x10000 <= addr < 0xFFFFFF00:
                    world.bad = addr
                return super().u32(addr)

            def _copy_in(lib, dst, data):
                for i in range(0, len(data) - 3, 4):
                    world.store(dst + i, 4, struct.unpack_from('<I', data, i)[0])
                for i in range(len(data) & ~3, len(data)):
                    world.store(dst + i, 1, data[i])
                return dst, None

            def _formatted(lib, fmt, arg):
                def one(m):
                    flags, wide, prec, kind = m[1], m[2], m[3], m[4]
                    if kind == b'%':
                        return b'%'
                    prec = _s32(arg()) if prec == b'*' else int(prec) if prec else None
                    v = arg()
                    if kind in b'di':
                        text = b'%d' % _s32(v)
                    elif kind == b'u':
                        text = b'%d' % (v & 0xFFFFFFFF)
                    elif kind in b'xX':
                        text = (b'%x' if kind == b'x' else b'%X') % (v & 0xFFFFFFFF)
                    elif kind == b'c':
                        text = bytes([v & 0xFF])
                    else:
                        text = lib.chars(v)[:prec]
                    if kind in b'diuxX':
                        sign, text = (b'-', text[1:]) if text[:1] == b'-' else (b'+' if b'+' in flags else b'', text)
                        text = sign + text.rjust(prec or 0, b'0').rjust(
                            int(wide or 0) - len(sign) if b'0' in flags else 0, b'0')
                    return text.ljust(int(wide or 0)) if b'-' in flags else text.rjust(int(wide or 0))
                return re.sub(rb'%([-+0 #]*)(\d*)(?:\.(\d+|\*))?l?([diuxXcs%])', one, fmt)

            def write_text(lib, dst, text):
                for i, c in enumerate(text + b'\0'):
                    world.store(dst + i, 1, c)

            def m_new(lib, _m, a):
                k = world.next('new')
                if OBJ_STEP - 0x100 <= a[0] < 0x100000:   # a table larger than an object's page
                    return lib.big_block(a[0]), None
                if world.sh.set.get(f'new#{k}.ret') == 0:
                    return 0, None                        # a set pins this allocation to fail (NULL)
                return world.sh.place(f'new#{k}', ''), None

            def m_delete(lib, _m, a):
                if lib_model.ARENA_LO <= a[0] < lib_model.ARENA_LO + lib_model.ARENA_SZ:
                    return 0, None             # a string's buffer
                name = world.name(a[0])
                if world.side == 'ours' and name.startswith('0x') and a[0] >= 0x10000:
                    return 0, None             # what our lock kept outside itself
                world.freed.add(name[1:])
                quiet = not a[0] or name in world.sh.nodes or re.search(r'\.n\d+$', name) \
                    or 'm_delete' in (world.case.get('skip') or ())
                return 0, None if quiet else [name]

            m_delete_ours = m_delete
        groups = ('cstring', 'crt', 'crt_str', 'crt_num', 'mem')
        addrs = {}
        for key, spec in lib_model.extra(*groups).items():
            if not key.endswith('_' + side):
                continue
            if side == 'orig':
                addrs[key] = spec
            elif isinstance(spec, tuple) and spec[0] == 'map':
                hit = _publics(map_path).get(spec[1])
                if hit:
                    addrs[key] = 0x400000 + hit
        self.lib = Lib(m, side, addrs)
        if side == 'orig':                     # CString::Mid(first), which the library table lacks
            m.add_stub({'name': 's_mid', 'kind': 'code', 'addr': 0x7FA93D, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                        'action': lambda _m, a: (self.lib.put(a[1], self.lib.get(a[0])[max(0, _s32(a[2])):]), (a[1], None))[1]})
            m.add_stub({'name': 's_mid', 'kind': 'code', 'addr': 0x7FA960, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,    # Mid(first, count)
                        'action': lambda _m, a: (self.lib.put(a[1], self.lib.get(a[0])[max(0, _s32(a[2])):][:max(0, _s32(a[3]))]), (a[1], None))[1]})
            m.add_stub({'name': 's_ctor_ch', 'kind': 'code', 'addr': 0x7FA7C1, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,    # CString(character, count)
                        'action': lambda _m, a: (self.lib.put(a[0], bytes([a[1] & 0xFF]) * max(0, _s32(a[2]))), (a[0], None))[1]})
        read = self.lib.chars
        self.lib.chars = lambda ptr: (self.touch(ptr), read(ptr))[1]     # an object is made when it is first read
        if side == 'ours':
            for sym in ('??2@YAPAXI@Z', '??3@YAXPAX@Z'):
                hit = _publics(map_path).get(sym)
                if hit and 0x400000 + hit not in m.stubs:
                    m.add_stub({'name': 'm_new' if sym[2] == '2' else 'm_delete', 'kind': 'code', 'addr': 0x400000 + hit, 'conv': 'cdecl',
                                'nargs': 1, 'pop': 0,
                                'action': self.lib.m_new if sym[2] == '2' else self.lib.m_delete})
            for sym, n in (('?Lock@CCriticalSection@@UAEHI@Z', 1), ('?Unlock@CCriticalSection@@UAEHXZ', 0),
                           ('??0CCriticalSection@@QAE@XZ', 0), ('??1CCriticalSection@@UAE@XZ', 0)):
                hit = _publics(map_path).get(sym)
                if hit and 0x400000 + hit not in m.stubs:      # a lock of our own, made before main
                    m.add_stub({'name': 'Lock', 'kind': 'code', 'addr': 0x400000 + hit, 'conv': 'thiscall',
                                'nargs': n, 'pop': 4 * n, 'action': lambda _m, a: (a[0], None)})
            hit = _publics(map_path).get('__Init_thread_epoch')
            if hit:                            # our local statics count as made
                m.uc.mem_write(0x7FF9E02C, struct.pack('<I', 0x7FF9E800))
                m.uc.mem_write(0x7FF9E800, struct.pack('<I', 0x7FF9E900))
                m.uc.mem_write(0x7FF9E900, struct.pack('<64I', *[0x7FFFFFFF] * 64))
                # the real loader copies the .tls template, and our CRT seeds both
                # epochs INT_MIN (thread_safe_statics.cpp epoch_start) — so the inline
                # `cmp guard,[epoch]; jg` fires for image-zero guards and the lazy copy
                # from .rdata runs (0x6FB440's two action tables, etc.); a 0/positive
                # epoch at the cell instead takes the fast path and reads zeroed tables
                tls = [va for name, va, _vs, _rs, _ro in m.pe.sections if name == '.tls'][0]
                m.uc.mem_write(0x7FF9E900 + (hit - tls), struct.pack('<i', -0x80000000))
            hit = _publics(map_path).get('?SetToken@CTlkTable@@QAEXABVCString@@0@Z')
            if hit:
                m.add_stub({'name': 'SetToken', 'kind': 'code', 'addr': 0x400000 + hit, 'conv': 'thiscall',
                            'nargs': 2, 'pop': 8, 'action': self.set_token})
            hit = _publics(map_path).get('??A?$CMapBase@VCString@@V1@@@QAEAAVCString@@ABV1@@Z')
            if hit:
                m.add_stub({'name': 'operator[]', 'kind': 'code', 'addr': 0x400000 + hit, 'conv': 'thiscall',
                            'nargs': 1, 'pop': 4, 'action': lambda _m, a: (self.token(a[1]), None)})
        for at, name in EXE_CRT.items() if side == 'orig' else ():
            _c, n, act = IMPORTS[name]
            m.add_stub({'name': name, 'kind': 'code', 'addr': at, 'conv': 'cdecl', 'nargs': n, 'pop': 0,
                        'action': lambda _m, raw, _f=act: _f(self, raw)})
        if side == 'orig':
            m.add_stub({'name': 'NewNode', 'kind': 'code', 'addr': 0x7FB2C1, 'conv': 'thiscall', 'nargs': 2,
                        'pop': 8, 'action': self.new_node})
            m.add_stub({'name': 'FreeNode', 'kind': 'code', 'addr': 0x7FBE35, 'conv': 'thiscall', 'nargs': 1,
                        'pop': 4, 'action': self.free_node})
            m.add_stub({'name': 'operator[]', 'kind': 'code', 'addr': 0x7FC1A5, 'conv': 'thiscall', 'nargs': 1,
                        'pop': 4, 'action': lambda _m, a: (self.token(a[1]), None)})
            m.add_stub({'name': 'RemoveAll', 'kind': 'code', 'addr': 0x7FB278, 'conv': 'thiscall', 'nargs': 0,
                        'pop': 0, 'action': self.remove_all})
            m.add_stub({'name': 'atexit', 'kind': 'code', 'addr': 0x7E74C6, 'conv': 'cdecl', 'nargs': 1,
                        'pop': 0, 'action': lambda _m, _a: (0, None)})
            m.add_stub({'name': 'CPlex', 'kind': 'code', 'addr': 0x7FB7A8, 'conv': 'stdcall', 'nargs': 3,
                        'pop': 12, 'action': self.plex})
            for at in LIST_REMOVE_AT:
                m.add_stub({'name': 'RemoveAt', 'kind': 'code', 'addr': at, 'conv': 'thiscall', 'nargs': 1,
                            'pop': 4, 'action': self.remove_at})
            # CSingleLock: locks are not compared (ours takes more of them)
            for at, n in ((0x7E6CBB, 2), (0x7E6CE2, 1), (0x7E6CF7, 0)):
                m.add_stub({'name': 'CSingleLock', 'kind': 'code', 'addr': at, 'conv': 'thiscall', 'nargs': n,
                            'pop': 4 * n, 'action': lambda _m, _a: (1, None)})
        for typ, text, *at in statics(map_path):
            at = at[side == 'ours']
            uc.mem_write(at, text if typ == 'CRect' else text.ljust(8, b'\0')[:8] if typ == 'CResRef' else
                         struct.pack('<I', self.text(text)))
        self.imports()
        self.callees()
        for spec in self.case.get('add_stubs') or ():   # a callee deeper than callees() descends
            at = spec['exe'] if self.side == 'orig' else 0x400000 + _publics(map_path)[spec['ours_map']]
            if at not in self.m.stubs:
                m.add_stub(dict(spec, addr=at, kind='code'))
        import unicorn
        uc.hook_add(unicorn.UC_HOOK_MEM_UNMAPPED, self.unmapped)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.vcall, begin=VT_LO + VT_CODE,
                    end=VT_LO + VT_CODE + VT_SZ)
        if shared.inp.get('trace'):
            uc.hook_add(unicorn.UC_HOOK_MEM_READ, self.on_read, begin=OBJ_LO,
                        end=OBJ_LO + OBJ_STEP * OBJ_MAX)

        def region(addr, _old=m._region):
            if OBJ_LO <= addr < OBJ_LO + OBJ_STEP * OBJ_MAX:
                return 'tib', addr
            r = _old(addr)
            return ('tib', addr) if r[0] in ('image', 'other', 'heap') else r

        def record(addr, size, value):
            self.remember(addr, size)          # the hook comes before the write
            self.log_write(addr, size, value)
        m._region = region
        m._rec_write = record
        m.at_end.append(self.outcome)

    # MFC's lists run for real on the original's side, over these two
    def new_node(self, _m, a):
        node = self.sh.place(f'new#{self.next("new")}', '')
        self.sh.nodes.add(self.name(node))
        for i, v in enumerate((a[2], a[1], 0)):
            self.store(node + 4 * i, 4, v)
        self.store(a[0] + 0xC, 4, self.lib.u32(a[0] + 0xC) + 1)
        return node, None

    def plex(self, _m, a):
        """A template list's node block (CPlex::Create): one node, as ours makes them."""
        node = self.sh.place(f'new#{self.next("new")}', '')
        self.sh.nodes.add(self.name(node))
        self.touch(node)
        self.touch(a[0])
        self.m.uc.mem_write(a[0] + 4, struct.pack('<I', 1))      # m_nBlockSize
        return node - 4, None

    def remove_at(self, _m, a):
        """A template list's RemoveAt: the links, then the node."""
        nxt, prev = self.lib.u32(a[1]), self.lib.u32(a[1] + 4)
        self.store(prev or a[0] + 4, 4, nxt)
        self.store(nxt + 4 if nxt else a[0] + 8, 4, prev)
        return self.free_node(_m, a)

    def remove_all(self, _m, a):
        """The original gives the nodes back with their block, ours one by one."""
        node, n = self.lib.u32(a[0] + 4), 0
        while node and n < 1000:
            self.freed.add(self.name(node)[1:])
            node, n = self.lib.u32(node), n + 1
        for off in (4, 8, 0xC):
            self.store(a[0] + off, 4, 0)
        return 0, None

    def free_node(self, _m, a):
        self.freed.add(self.name(a[1])[1:])
        n = self.lib.u32(a[0] + 0xC) - 1
        self.store(a[0] + 0xC, 4, n)
        if not n:
            self.store(a[0] + 4, 4, 0)
            self.store(a[0] + 8, 4, 0)
        return 0, None

    @staticmethod
    def may_point(typ, off):
        if typ not in headers():
            return True
        for o, n, t, _p in leaves_of(typ):
            if o <= off < o + n:
                return t.endswith('*') or t == 'CString' or t in STRPTR or bool(LISTS.match(t))
        return True

    # -- memory --------------------------------------------------------------
    def remember(self, addr, size):
        if 0x400000 <= addr < 0x400000 + self.pe.span:
            for i, b in enumerate(self.m.uc.mem_read(addr, size)):
                self.first.setdefault(addr + i, b)

    @staticmethod
    @memo
    def small(typ, off):
        """Is there a member of one or two bytes at this exe offset?"""
        return typ in headers() and any(o == off and n < 4 or t == 'CKeyInfo' and 0 <= off - o < n and (off - o) % 8 == 4
                                        for o, n, t, _p in leaves_of(typ))

    def store(self, addr, size, value):
        self.touch(addr)
        self.remember(addr, size)
        self.m.uc.mem_write(addr, struct.pack('<I', value & 0xFFFFFFFF)[:size])
        self.log_write(addr, size, value)

    def log_write(self, addr, size, value):
        if OBJ_LO <= addr < OBJ_LO + OBJ_STEP * OBJ_MAX:
            tag = self.pointer(value & 0xFFFFFFFF) if size == 4 else None
            for i in range(size):
                self.log[addr + i] = (tag, i) if tag else None
        elif 0x400000 <= addr < 0x400000 + self.pe.span:
            self.globals.append((addr, size, value))

    def touch(self, addr):
        if OBJ_LO <= addr < OBJ_LO + OBJ_STEP * OBJ_MAX:
            k = (addr - OBJ_LO) // OBJ_STEP
            if k not in self.made and self.sh.object(k):
                self.make(k)
            return True
        return False

    def unmapped(self, uc, _access, addr, _size, _value, _ud):
        if self.touch(addr):
            k = (addr - OBJ_LO) // OBJ_STEP
            return k in self.made
        self.bad = addr
        return False

    def on_read(self, _uc, _a, addr, size, _v, _ud):
        self.reads.append((addr, size))

    def object_at(self, v):
        k = (v - OBJ_LO) // OBJ_STEP
        hit = self.sh.object(k) if 0 <= k < OBJ_MAX else None
        return hit if hit and hit[2] == v and not hit[0].startswith(('new#', 'heap#')) else None

    def label_at(self, addr):
        """(key, type, where in its dword) of the draw a byte of an object comes from, for `set`."""
        k = (addr - OBJ_LO) // OBJ_STEP
        if not 0 <= k < OBJ_MAX or not self.sh.object(k):
            return None
        label, typ, base = self.sh.object(k)
        off = addr - base
        if off < 0 or label.startswith('new#'):
            return None
        if typ.startswith('node:'):
            return (f'{label}.data', typ.split(':', 3)[1], 0) if off >= 8 else \
                (label.rpartition('.n')[0] + '.count', 'count', 0) if off < 4 else None
        if typ.startswith('array:'):
            elem = typ.split(':')[1]
            unit = 4 if elem.endswith('*') or elem == 'CString' else 1 if elem in BYTES1 else 2 if elem in BYTES2 else \
                4 if elem in SCALARS else class_size(elem)
            if elem.endswith('*') or elem == 'CString' or elem in SCALARS:
                return f'{label}[{off // unit}]', elem, off % unit
            label, typ, off = f'{label}[{off // unit}]', elem, off % unit
        if typ == 'CResRef':
            return (label + '.name', typ, 0) if off < 8 else None
        if typ in headers() and typ not in POD and exe_flat(typ):
            hit = leaf_at(typ, off)
            if hit:
                o, n, t, path = hit
                key = f'{label}.{path}'
                if LISTS.match(t):
                    return (key + '.count', 'count', 0) if off - o in (4, 8, 0xC) else None
                if VECTOR.match(t) or PTR_ARRAY.match(t):
                    return key + '.count', 'count', 0
                if t in POD:
                    return f'{key}.{(off - o) & ~3}', 'int', (off - o) & 3
                return (key, t, off - o) if n <= 4 else (key, t, 0) if t == 'CResRef' else \
                    (f'{key}.{(off - o) & ~3:#x}', t, (off - o) & 3)
            return f'{label}.{off & ~3:#x}', self.sh.fix.get(f'{label}.{off & ~3:#x}', '?'), off & 3
        unit = 1 if typ in BYTES1 else 2 if typ in BYTES2 else 4
        key = f'{label}.{off & ~(unit - 1):#x}'
        return key, self.sh.fix.get(key) or typ or 'int', off & (unit - 1)

    @staticmethod
    def scalar_size(t):
        return 1 if t in BYTES1 else 2 if t in BYTES2 else 4

    def reached(self, *addrs):
        """The library, once the objects that a copy goes through exist."""
        for a in addrs:
            if a:
                self.touch(a)
        return self.lib

    def make(self, k):
        """The object's memory, drawn at exe offsets and laid out for this side."""
        label, typ, base = self.sh.object(k)
        self.m.uc.mem_map(base & ~(OBJ_STEP - 1), OBJ_STEP)
        self.made[k] = None
        sh = self.sh
        key = (sh.inp.get('seed', 0), label, typ, tuple(sh.dict or ()), repr(sh.ranges), sh.mine(label, sh.set), sh.mine(label, sh.fix),
               sh.ids.get(label), self.case['object'] if label == 'chitin' else None)
        kept = REG.contents.get(key)
        if kept is None:
            outer, sh.placed = sh.placed, []
            data, maps = self.content(label, typ)
            kept = REG.contents[key] = (data, maps, sh.placed)
            sh.placed = outer
        data, maps, placed = kept
        self.sync()
        for name, t in placed:
            if not sh.types.get(name):
                sh.types[name] = t
        if self.side == 'ours' and maps:
            fwd, _back, size, _names = maps
            out = bytearray(b'\xA5' * max(size, 4))
            for e, o in fwd.items():
                if e < len(data) and o < len(out):
                    out[o] = data[e]
            data = bytes(out)
        self.m.uc.mem_write(base, bytes(data))
        self.made[k] = (bytes(data), maps)

    def content(self, label, typ):
        sh, pack = self.sh, struct.pack
        if typ.startswith('node:'):
            # 'node:<element type>:<how many follow>:<index>'
            _n, elem, left, idx = typ.split(':', 3)
            owner = label.rpartition('.n')[0]
            nxt = sh.place(f'{owner}.n{int(idx) + 1}', f'node:{elem}:{int(left) - 1}:{int(idx) + 1}') \
                if int(left) else 0
            prv = sh.place(f'{owner}.n{int(idx) - 1}') if int(idx) else 0
            return pack('<III', nxt, prv, self.value(label + '.data', elem, 4)), None
        if typ.startswith('array:'):
            _a, elem, cnt = typ.split(':')
            if elem.endswith('*'):
                return pack(f'<{cnt}I', *(self.value(f'{label}[{i}]', elem, 4) for i in range(int(cnt)))), None
            if elem in SCALARS:
                w = 1 if elem in BYTES1 else 2 if elem in BYTES2 else 4
                return b''.join(pack('<I', self.value(f'{label}[{i}]', elem, w) & 0xFFFFFFFF)[:w]
                                for i in range(int(cnt))), None
            return b''.join(self.content(f'{label}[{i}]', elem)[0] for i in range(int(cnt))), None
        if typ == 'CString':
            return pack('<I', self.string(label)), None
        if LISTS.match(typ):
            return self.list_head(label, typ), None
        if typ in POD or typ == 'CResRef' or typ not in headers() or not exe_flat(typ):
            unit = 1 if typ in BYTES1 else 2 if typ in BYTES2 else 4
            if typ == 'CResRef':
                return sh.text(label + '.name' if label + '.name' in sh.set else label).ljust(8, b'\0')[:8], None
            n = 0x400
            out = bytearray()
            for off in range(0, n, unit):
                key = f'{label}.{off:#x}'
                raw = sh.set.get(key + ':type', '')   # raw memory typed by the set
                v = self.value(key, raw if raw and ':' not in raw else sh.fix.get(key)
                               or (typ if typ.endswith('*') else ''), unit)
                out += pack('<I', v & 0xFFFFFFFF)[:unit]
            return bytes(out), None
        size = class_size(typ)
        out = bytearray(size)
        for off in range(0, size - 3, 4):
            out[off:off + 4] = pack('<I', draw(sh.inp.get('seed', 0), label, off) & 0x303)
        for off, n, t, path in leaves_of(typ):
            key = f'{label}.{path}'
            if t == 'CResRef':
                out[off:off + n] = sh.text(key).ljust(8, b'\0')[:n]
            elif t in POD:
                for i in range(0, n, 4):
                    out[off + i:off + i + 4] = pack('<I', sh.number(f'{key}.{i}') & 0xFFFFFFFF)
            elif VECTOR.match(t):
                elem, unit = VECTOR.match(t)[1], class_size(VECTOR.match(t)[1])
                cnt = sh.set.get(key + '.count')
                if cnt is None:
                    cnt = draw(sh.inp.get('seed', 0), key) % 4
                at = sh.place(key + '.items', f'array:{elem}:{cnt}') if cnt else 0
                out[off:off + n] = pack('<4I', 0, at, at + cnt * unit, at + cnt * unit)
            elif PTR_ARRAY.match(t):           # vtable, data, size, room, step
                at = sh.place(key + '.items', f'array:{PTR_ARRAY.match(t)[1]}*:64')
                cnt = sh.set.get(key + '.count', 64)
                out[off:off + n] = pack('<5I', self.vtable(t), at, cnt, 64, 0)[:n]
            elif t == 'CCriticalSection':
                out[off:off + 4] = pack('<I', self.vtable(t))
            elif LISTS.match(t):
                out[off:off + n] = self.list_head(key, t)[:n]
            else:
                for i in range(0, n, 4):
                    k = key if n <= 4 else f'{key}.{i:#x}'
                    w = min(4, n - i)
                    out[off + i:off + i + w] = pack('<I', self.value(k, sh.fix.get(k) or t, w) & 0xFFFFFFFF)[:w]
        for key, t in sh.fix.items():          # pointers no declaration names
            m = re.fullmatch(re.escape(label) + r'\.(0x[0-9a-f]+)', key)
            if m and int(m[1], 16) + 4 <= size:
                off = int(m[1], 16)
                out[off:off + 4] = pack('<I', self.value(key, t, 4) & 0xFFFFFFFF)
        for off, t in tables_of(typ):
            out[off:off + 4] = pack('<I', self.vtable(t))
        if is_virtual(typ):
            out[0:4] = pack('<I', self.vtable(typ))
        return bytes(out[:size]), field_maps(typ, self.pdb)

    def list_head(self, key, t):
        """An MFC list of up to three nodes."""
        sh = self.sh
        m = re.match(r'CTypedPtrList<\s*\w+\s*,\s*(.*?)\s*>$', t) or \
            re.match(r'CList<\s*(.*?)\s*,', t)
        elem = m[1] if m else 'CString' if t == 'CStringList' else 'void*'
        cnt = sh.set.get(key + '.count')
        if cnt is None:
            cnt = draw(sh.inp.get('seed', 0), key) % 4
        head = sh.place(f'{key}.n0', f'node:{elem}:{cnt - 1}:0') if cnt else 0
        tail = 0
        for i in range(cnt):
            tail = sh.place(f'{key}.n{i}', f'node:{elem}:{cnt - 1 - i}:{i}')
        return struct.pack('<7I', self.vtable(t), head, tail, cnt, 0, 0, 10)

    NEVER_NULL = re.compile(r'^(chitin|game)\b|m_pManager$|m_pPanel$|^new#')

    def value(self, key, typ, size):
        """One scalar member, stub result or argument."""
        sh = self.sh
        if size == 4 and str(sh.set.get(key)).startswith('&'):
            return sh.place(*sh.set[key][1:].split(':', 1))   # another object of this world, by name (:type)
        if typ == 'CString':
            return self.string(key)
        if typ in STRPTR or typ in ('const char*', 'char*'):
            return self.string(key)
        if typ.endswith(('*', '&')) and size == 4:
            to = re.sub(r'\bconst\b', '', typ[:-1]).strip()
            if key.startswith('chitin.m_pEngine') and to == self.case['object'] and key not in sh.set:
                return sh.place('this', to)    # there is one of each screen
            if isinstance(sh.set.get(key), int):
                return sh.set[key]
            if to == 'CString' and key.endswith('m_pArray'):
                return sh.place(key, 'array:CString:4096')   # the cells of a 2DA table
            to = sh.set.get(key + ':type') or {'CGameObject': 'CGameSprite', 'CGameAIBase': 'CGameSprite',
                                               'void': ''}.get(to, to)
            return sh.place(key, to)
        m = PANEL_ID.search(key)
        if m and key not in sh.set:            # a panel or control found by its id has that id
            return int(m[1], 16)
        if key.endswith('.m_id') and key[:-5] in sh.ids and key not in sh.set:
            return sh.ids[key[:-5]]            # the object found by an id has that id
        return sh.number(key, size, typ in ('BOOL', 'BOOLEAN'))

    def string(self, key):
        """A CString's characters, header in front, as an object of its own."""
        text = self.sh.text(key)
        if ('GetAt#' in key or 'm_pArray[' in key) and not isinstance(self.sh.set.get(key), bytes):      # a table's cell
            text = NUMBERS[draw(self.sh.inp.get('seed', 0), key) % len(NUMBERS)]
        self.texts.setdefault(text, []).append(key)
        return self.text(text)

    def token(self, key):
        """The cell of a CMapStringToString: `token<KEY>`."""
        return self.sh.place('token<' + self.lib.chars(self.lib.u32(key) if self.side == 'ours' else key)
                             .decode('latin-1') + '>', 'CString')

    def set_token(self, _m, a):
        self.store(self.token(a[1]), 4, self.lib.u32(a[2]))
        return 0, None

    def text(self, text):
        ptr = REG.text(text)
        self.sync()
        return ptr

    def sync(self):
        """Copy in the texts the other side added since."""
        if len(REG.blob) > self.have:
            self.m.uc.mem_write(STR_LO + self.have, bytes(REG.blob[self.have:]))
            self.have = len(REG.blob)

    def chars(self, ptr):
        if self.touch(ptr) and False:
            return b''
        try:
            n = struct.unpack('<i', self.m.uc.mem_read(ptr - 8, 4))[0]
            if 0 <= n < 0x1000:
                text = bytes(self.m.uc.mem_read(ptr, n))
                if b'\0' not in text:
                    return text
            return self.lib.chars(ptr)
        except Exception:
            return b'<unreadable %x>' % ptr

    # -- names ---------------------------------------------------------------
    def name(self, v):
        return self.pointer(v) or hex(v)

    def pointer(self, v):
        """What a dword points at, by name; None for a plain number."""
        if all(0x20 < b < 0x7F for b in struct.pack('<I', v & 0xFFFFFFFF)):
            return None                        # four letters, not an address
        if 0x202020 <= v < 0x7F0000 and all(0x20 < b < 0x7F for b in struct.pack('<I', v)[:3]):
            return None                        # three letters and the end of a name
        if 0x20 in struct.pack('<I', v & 0xFFFFFFFF) and all(0x20 <= b < 0x7F for b in struct.pack('<I', v & 0xFFFFFFFF)):
            return None                        # text with a blank in it (']:  ' of a chat line), not an address
        if v in (0xFFFFFF, 0xFF0000, 0x800000):
            return None                        # white, blue and a class bit, inside our image's data
        if v >> 24 == 0x20 and all(0x20 < b < 0x7F for b in struct.pack('<I', v)[:3]):
            return None                        # the last letters of a name and its blank
        if 0x1000000 <= v < 0x10000000 and all(b < 0x10 for b in struct.pack('<I', v)):
            return None                        # four small numbers, inside our image's data
        if v in (0x20455243, 0x746C75, 0x1000000, 0x1010000, 0x3FF00000):  # 'CRE ', 'ult', two flags, 1.0's upper half
            return None
        import lib_model
        import machine
        k = (v - OBJ_LO) // OBJ_STEP
        if 0 <= k < OBJ_MAX and self.sh.object(k):
            label, _t, base = self.sh.object(k)
            off = v - base
            maps = (self.made.get(k) or (None, None))[1]
            if self.side == 'ours' and off > 0:            # before the object there is no member
                if maps is None:
                    maps = field_maps(_t, self.pdb)
                if maps:
                    off = maps[3].get(off, 0x100000 + off)
            if label == 'result':              # the caller's cell; the original often fills a copy first
                return 'stack'
            return f'&{label}' + (f'+{off:#x}' if off else '')
        if lib_model.ARENA_LO <= v < lib_model.ARENA_LO + lib_model.ARENA_SZ or STR_LO <= v < STR_LO + 0x100000:
            return f'"{self.chars(v).decode("latin-1")}"'
        if VT_LO <= v < VT_LO + VT_SZ:
            return 'vtable'
        if 0x401000 <= v < 0x400000 + self.pe.span:
            vt = vtable_class(self.pe, v, self.case['map'] if self.side == 'ours' else None)
            if vt:
                return f'vtable {vt}'
            if self.side == 'ours' and v in VT_SEEN.get((self.case['map'], None), ()):
                return 'image'                 # a list template's: its first address may look like text
            try:
                text = self.lib.chars(v)[:200]
            except Exception:
                return 'image'
            if all(32 <= c < 127 or c in (9, 10, 13) for c in text):
                return f'"{text.decode("latin-1")}"'
            return 'image'
        if machine.STACK_LO <= v < machine.STACK_LO + machine.STACK_SZ:
            return 'stack'
        return None

    def next(self, name):
        k = self.count.get(name, 0)
        self.count[name] = k + 1
        return k

    # -- calls ---------------------------------------------------------------
    def vtable(self, typ):
        return REG.vtable(typ)

    def vcall(self, uc, addr, _size, _ud):
        from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP
        off = addr - VT_LO - VT_CODE
        typ, slot = REG.vt_names[off // 0x1000], off % 0x1000
        if LISTS.match(typ) and slot == 4:     # `delete list`
            from unicorn.x86_const import UC_X86_REG_ECX as ECX
            at = uc.reg_read(ECX)
            self.remove_all(None, [at])
            own = self.name(at)[1:]
            self.freed.add(own)                # with the nodes taken out of it before
            self.freed.update(x for x in (self.sh.object(k)[0] for k in self.made) if x.startswith(own + '.n'))
            self.m.calls.append(['delete list', [self.name(at)], None, False])
            esp = uc.reg_read(UC_X86_REG_ESP)
            uc.reg_write(UC_X86_REG_EIP, struct.unpack('<I', uc.mem_read(esp, 4))[0])
            uc.reg_write(UC_X86_REG_ESP, esp + 8)
            return
        if typ == 'CCriticalSection' and self.side == 'orig':
            raise RuntimeError('world: a lock used without CSingleLock')
        params, ret, name, static = self.slot(typ, slot)
        if RUN_VIRTUAL.search(static) or static in (self.case.get('real') or ()):
            sig = next((s for s in self.sigs.values() if s.name == static), None)
            at = (sig.addr, sig.ours) if sig else \
                (GETTERS[static], our_functions(self.case['map'])[static][0][0])
            uc.reg_write(UC_X86_REG_EIP, at[self.side != 'orig'])
            return
        esp = uc.reg_read(UC_X86_REG_ESP)
        back = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        n = sum(stack_dwords(p) for p in params) + (self.sret(ret) is not None)
        raw = list(struct.unpack('<%dI' % n, uc.mem_read(esp + 4, 4 * n))) if n else []
        ecx = uc.reg_read(UC_X86_REG_ECX)
        val = self.answer(name, ret, params, ecx, raw, True)
        uc.reg_write(UC_X86_REG_ESP, esp + 4 + 4 * n)
        uc.reg_write(UC_X86_REG_EAX, val & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EIP, back)

    def slot(self, typ, slot):
        """(params, ret, name, static) of a virtual, read from OUR vtable."""
        over = self.case.get('slots', {}).get((typ, slot)) or self.case.get('slots', {}).get(slot)
        if over:
            return over[0], over[1], f'{typ}->vt[{slot:#x}]', ''
        if self.side == 'orig' and typ.endswith('VariableHash') and slot in (4, 8):
            slot = 12 - slot                   # our compiler puts two virtuals of one name the other way round
        cls = typ
        names = by_address(self.case['map'])
        pub = _publics(self.case['map'])
        vt = pub.get(f'??_7{cls}@@6B@')
        if vt is None:
            subs = [c for c, r in headers().items() if typ in r['bases'] and f'??_7{c}@@6B@' in pub]
            if not subs:
                raise RuntimeError(f'world: no vtable of {typ} (slot {slot:#x})')
            vt = pub[f'??_7{subs[0]}@@6B@']
        pe = self.case['pe_ours']
        fn = struct.unpack_from('<I', pe.data, pe.foff(vt + slot))[0]
        # Past the end of its table stands anything: a 0, or the next class's text.
        hop = pe.data[pe.foff(fn - 0x400000):][:5] if pe.section_of(fn - 0x400000) == '.text' else b''
        if fn not in names and hop[:1] == b'\xE9':
            fn = (fn + 5 + struct.unpack('<i', hop[1:])[0]) & 0xFFFFFFFF
        if fn not in names:                    # pure here: ask a class that has it
            for sub, r in headers().items():
                if typ in r['bases'] and f'??_7{sub}@@6B@' in pub:
                    try:
                        params, ret, name, _s = self.slot(sub, slot)
                        return params, ret, f'{typ}->' + name.split('->')[-1], ''
                    except RuntimeError:
                        continue
            raise RuntimeError(f'world: {typ} slot {slot:#x} -> {fn:#x} has no name')
        friendly, params, ret = names[fn]
        return params, ret, f'{typ}->{friendly.split("::")[-1]}', friendly

    def callees(self):
        """Stubs for the labelled functions."""
        real = {s.name for s in self.sigs.values() if REAL.match(s.name)} - set(self.case.get('stub') or ())
        real |= set(self.case.get('real') or ())
        calls = direct_calls(self.exe_path, self.case['exe'], self.case['size'])
        todo = [self.sigs[a] for a in calls if a in self.sigs and a != self.case['exe']]
        for a in calls:                       # what a callee that runs for real calls
            if a not in self.sigs or self.sigs[a].name in real:   # or that has no name (a template's)
                todo += [self.sigs[b] for b in direct_calls(self.exe_path, a, extent(a)) if b in self.sigs]
        deeper = [self.sigs[a] for a in calls if a in self.sigs and self.sigs[a].name in real and a != self.case['exe']]
        seen = {self.case['exe']}
        while deeper:                        # a real callee's real callee: what that one calls is stubbed too
            sig = deeper.pop()
            if sig.addr in seen:
                continue
            seen.add(sig.addr)
            for b in direct_calls(self.exe_path, sig.addr, extent(sig.addr)):
                if b in self.sigs:
                    todo.append(self.sigs[b])
                    if self.sigs[b].name in real:
                        deeper.append(self.sigs[b])
        for sig in dict.fromkeys(todo):
            if sig.name in real:
                continue
            at = sig.addr if self.side == 'orig' else sig.ours
            if at is None or at in self.m.stubs:
                continue
            if self.side == 'orig' and sig.ours is None:
                continue                      # inline in ours: runs for real here
            if self.case['exe'] == sig.addr or self.side == 'orig' and sig.addr in EMPTY:
                continue
            if self.side == 'ours':
                for twin in TWINS.get(sig.addr, ()):
                    for t in our_functions(self.case['map']).get(twin, ()):
                        if t[0] in self.m.stubs:
                            continue
                        self.m.add_stub({'name': sig.name, 'kind': 'code', 'addr': t[0], 'conv': 'thiscall',
                                         'nargs': len(sig.params), 'pop': 4 * len(sig.params),
                                         'action': self.stub(sig, 4 * len(sig.params), len(sig.params))})
            sret = self.sret(sig.ret) is not None
            want = sum(stack_dwords(p) for p in sig.params) + sret
            pop = ret_pop(self.exe_path, sig.addr)
            n = max(want, pop // 4)
            if '...' in sig.params:            # the original's variadic members take `this` first
                n = 12
            self.m.add_stub({'name': sig.name, 'kind': 'code', 'addr': at,
                             'conv': 'thiscall' if sig.thiscall else 'cdecl', 'nargs': n,
                             'pop': pop if self.side == 'orig' else (4 * n if sig.thiscall else 0),
                             'action': self.stub(sig, pop, want)})
        for at in self.case.get('mute') or () if self.side == 'orig' else ():
            pop = ret_pop(self.exe_path, at)   # what only the original does, a message to other players
            self.m.add_stub({'name': 'muted', 'kind': 'code', 'addr': at, 'conv': 'thiscall', 'nargs': pop // 4, 'pop': pop,
                             'action': lambda _m, _a: (0, None)})
        if self.side == 'ours':                # our handle for a stored pointer is the pointer here
            for name in ('iwd2r::MarshalPtr', 'iwd2r::UnmarshalPtr'):
                for at, *_rest in our_functions(self.case['map']).get(name, ()):
                    if at not in self.m.stubs:
                        self.m.add_stub({'name': name, 'kind': 'code', 'addr': at, 'conv': 'cdecl', 'nargs': 1,
                                         'pop': 0, 'action': lambda _m, raw: (raw[0], None)})
            # our static locks were never constructed here
            for name in ('CCriticalSection::Lock', 'CCriticalSection::Unlock'):
                for at, params, *_rest in our_functions(self.case['map']).get(name, ()):
                    n = len([p for p in params if p != 'void'])
                    if at not in self.m.stubs:
                        self.m.add_stub({'name': name, 'kind': 'code', 'addr': at, 'conv': 'thiscall', 'nargs': n,
                                         'pop': 4 * n, 'action': lambda _m, _raw: (1, None)})

    def stub(self, sig, pop, want):
        params = list(sig.params)
        while pop and params and sum(stack_dwords(p) for p in params) + (self.sret(sig.ret) is not None) > pop // 4:
            params.pop()                       # one the original does not take

        def action(_m, raw):
            ecx = raw.pop(0) if sig.thiscall else None
            if '...' in params and self.side == 'orig' and sig.cls:
                raw.pop(0)
            if self.side == 'orig' and sig.thiscall and ecx < 0x10000:
                self.bad = ecx                 # a NULL receiver: the original would fault inside
                self.m.error = 'NULL receiver'
                self.m.uc.emu_stop()
                return 0, None
            if sig.name == 'CUtil::UtilAssert':
                # what went before counts too: a set that stops here still compares its calls
                self.m.terminated = ('assert', [f'{c[0]}{c[1]}' for c in self.m.calls if not c[3]])
                self.m.uc.emu_stop()
                return 0, None
            if pop and pop // 4 != want:
                self.m.calls.append([f'{sig.name}: declared {want} dwords, the original pops {pop // 4}',
                                     [], None, True])
            return self.answer(sig.name, sig.ret, params, ecx, raw), None
        return action

    @staticmethod
    def sret(ret):
        ret = ret.strip()
        if ret in POD:
            return POD[ret]
        if ret == 'CString':
            return 4
        if ret == 'CResRef':
            return 8
        if STD_LIST.match(ret):
            return 12
        if ret and not ret.endswith(('*', '&')) and ret in headers() and exe_flat(ret):
            return class_size(ret)
        return None

    def answer(self, name, ret, params, ecx, raw, virtual=False):
        """Record one call by its declared types; draw its result."""
        sh = self.sh
        self.called = name
        short = name if virtual else name.split('::')[-1] if '::' in name else name
        pure = PURE.get(name) or name in (self.case.get('pure') or ())
        if pure:                       # a lookup: the same question has the same answer
            tag = f'{self.name(ecx)[1:]}.{short}({",".join(self.show(p, [v]) for p, v in zip(params, raw))})'
            ret = self.control_type(params, raw) if pure == 'control' else ret
            if pure is True and not ret.endswith('*'):
                self.asked[tag] = ret          # the search may change the answer
            self.last_pure = tag
            return self.value(tag, ret, 4)
        k = self.next(name)
        tag = f'{short}#{k}'
        i = 0
        out = 0
        size = self.sret(ret)
        cell = None
        if size is not None:
            cell, i = raw[0], 1
        rec = [] if ecx is None else [self.name(ecx)]
        ctor = '::' in name and name.split('::')[-1] == name.split('::')[0]
        if ctor and ecx and OBJ_LO <= ecx < OBJ_LO + OBJ_STEP * OBJ_MAX:
            obj = sh.object((ecx - OBJ_LO) // OBJ_STEP)
            if obj and obj[0].startswith('new#') and not obj[1] and ecx == obj[2]:
                sh.types[obj[0]] = name.split('::')[0]
        # a constructor, destructor or copy on the caller's stack is the
        # compiler's business: what it made shows where it is used
        skip = name in (self.case.get('skip') or ()) or name.startswith('CCriticalSection') \
            or (rec[:1] == ['stack'] and (ctor or '::~' in name or name.endswith('operator=')))
        if name == 'CItem::operator=' and self.name(raw[0]) == 'stack' and rec[0].startswith('&new#'):
            at = field_maps('CItem', self.pdb)[0] if self.side == 'ours' else {o: o for o in range(0x24)}
            skip = skip or not any(self.m.uc.mem_read(raw[0] + at[o], 1)[0] for o in range(0xC, 0x24) if o in at)     # an empty item copied into a new one
        outs = []
        for j, p in enumerate(params):
            if p == '...':
                rec.append(self.variadic(raw[i - 1], raw[i:]))
                break
            if (name, j) in BYTE_REFS:
                p = 'const BYTE&'
            n = stack_dwords(p)
            vals = raw[i:i + n]
            i += n
            other = EXE_PARAMS.get((name, j)) if self.side == 'orig' else None
            if other == 'CString' and 'CResRef' in p:                # the name ours has made already
                rec.append(repr(self.chars(vals[0])[:8].upper()))
                continue
            if f'{name}:{j}' in (self.case.get('low') or ()):       # the original reads its lower half only
                vals = [vals[0] & 0xFFFF]
            if self.side == 'orig' and f'{name}:{j}' in (self.case.get('deref') or ()):    # by reference there, by value in ours
                vals = [self.lib.u32(vals[0])]
            rec.append(self.show(other or p, vals))
            dw = (self.case.get('dwords') or {}).get(name, {}).get(j)
            if dw and vals and vals[0]:      # the pointed-to struct's fields are the claim
                rec[-1] += '->' + ','.join('%08x' % struct.unpack(   # (machine.py's arg_dwords)
                    '<I', self.m.uc.mem_read(vals[0] + off, 4))[0] for off in dw)
            base = re.sub(r'\bconst\b', '', p).strip()
            if f'{name}:{j}' in (self.case.get('pointed') or ()) and vals[0] > 0x10000:   # what it points to is compared too
                rec[-1] += self.pointed(base, vals[0])
            if (name, j) in IN_ONLY or f'{name}:{j}' in (self.case.get('no_fill') or ()) \
                    or 'const' in p.split() or p.startswith('const ') or not base.endswith(('*', '&')) \
                    or not vals or not vals[0]:
                continue
            outs.append((f'{tag}.out{j}', base[:-1].strip(), vals[0], base[-1]))
        if name in ('CGameObjectArray::GetShare', 'CGameObjectArray::GetDeny'):
            sh.ids[tag + '.out2'] = raw[0]
        rec += [f'while {x}' for x in self.statics_written()] if self.globals else []
        self.m.calls.append([name, rec, None, skip])
        if name == 'CStore::SetResRef' and raw[0] > 0x10000 and ecx:   # the store knows its name afterwards
            self.touch(raw[0])
            data = bytes(self.m.uc.mem_read(raw[0], 8))
            self.store(ecx, 4, struct.unpack_from('<I', data)[0])
            self.store(ecx + 4, 4, struct.unpack_from('<I', data, 4)[0])
        if name == 'C2DArray::Load' and self.name(ecx) == 'stack':     # rows of one cell (or `.cols.count`), as many as the set says
            at = field_maps('C2DArray', self.pdb)[0] if self.side == 'ours' else {o: o for o in (0x10, 0x14, 0x18, 0x20, 0x22)}
            self.store(ecx + at[0x18], 4, sh.place(tag + '.cells', 'array:CString:64'))
            self.store(ecx + at[0x20], 2, sh.set.get(tag + '.cols.count', 1))
            self.fill(tag + '.rows.count', 'SHORT', ecx + at[0x22], '&')
            if sh.set.get(tag + '.names'):     # the header line (columns) and the row labels: two CString arrays
                self.store(ecx + at[0x10], 4, sh.place(tag + '.namesx', f'array:CString:{sh.set.get(tag + ".cols.count", 1)}'))
                self.store(ecx + at[0x14], 4, sh.place(tag + '.namesy', f'array:CString:{sh.set.get(tag + ".rows.count", 1) or 1}'))
        if name in ('CStore::SetResRef', 'CStore::CStore') and params and self.name(ecx) == 'stack':     # a store of the function's own
            at = field_maps('CStore', self.pdb)[0] if self.side == 'ours' else {8: 8, 0xFC: 0xFC}
            self.fill(tag + '.type.count', 'DWORD', ecx + at[8], '&')
            self.fill(tag + '.rows.count', 'DWORD', ecx + at[0xFC], '&')
            if sh.set.get(tag + '.loaded'):     # a store that really loaded (CStore::SetResRef): version "STORV9.0" + a temp-dir copy
                self.store(ecx + at.get(0x124, 0x124), 4, 0x524F5453)      # "STOR"
                self.store(ecx + at.get(0x124, 0x124) + 4, 4, 0x302E3956)  # "V9.0"
                self.store(ecx + at.get(0x12C, 0x12C), 4, 1)
        if name == 'CStore::GetItem' and self.name(ecx) == 'stack' and self.name(raw[1]) == 'stack':
            at = field_maps('CItem', self.pdb)[0] if self.side == 'ours' else {o: o for o in range(0x24)}
            for o, t in ((0xC, 'CResRef'), (0x18, 'WORD'), (0x1A, 'WORD'), (0x1C, 'WORD'), (0x1E, 'WORD'), (0x20, 'DWORD')):
                self.fill(f'{tag}.out1.{o:#x}', t, raw[1] + at[o], '&')
        for key, t, at, how in outs:
            self.fill(key, t, at, how)
        if name == 'CUtil::SplitString' and sh.set.get(tag + '.rest'):     # the text that did not fit: the second string out
            self.fill(tag + '.rest', 'CString', raw[4] + 4, '&')
        if name == 'CGameArea::GetAllInRangeBack' and sh.set.get(tag + '.head'):
            # fill() has no MFC branch: the targets list is CTypedPtrList<CPtrList, LONG*>
            # (vptr +0, m_pNodeHead +4, m_pNodeTail +8, m_nCount +0xC, CNode::data +8,
            # the same offsets the exe reads at 40d00f/40d017/40d01b).  The set keys
            # <tag>.head/<tag>.count/<tag>.id let a case plant the caller's list so the
            # first-target arm runs on both sides.  Nothing happens without the key.
            node = sh.place(tag + '.n0', '')                             # a list node: m_delete stays quiet
            self.touch(node)
            self.store(raw[4] + 4, 4, node)                              # m_pNodeHead
            self.store(raw[4] + 8, 4, node)                              # m_pNodeTail
            self.store(raw[4] + 0xC, 4, sh.number(tag + '.count') or 1)  # m_nCount
            self.store(node + 8, 4, sh.number(tag + '.id'))              # the id the caller reads
        if cell is not None:
            self.fill(tag + '.ret', ret, cell, '&')
            return cell
        if ctor:
            return ecx
        if not ret or ret == 'void':
            return 0xCCCCCCCC
        w = 1 if ret in BYTES1 else 2 if ret in BYTES2 else 4
        if self.case.get('clean') and w < 4:
            return self.value(tag + '.ret', ret, 4) & (1 << 8 * w) - 1
        if name in ERROR_CODES and tag + '.ret' not in sh.set:
            out = 0 if draw(sh.inp.get('seed', 0), tag) % 6 else 1
        else:
            out = self.value(tag + '.ret', ret, 4)
        if w == 1:                     # the upper bytes of AL are anybody's
            return 0xCCCCCC00 | (out & 0xFF)
        return 0xCCCC0000 | (out & 0xFFFF) if w == 2 else out

    def control_type(self, _params, raw):
        """The class our source casts the control to."""
        casts = control_casts(self.case['exe'])
        return self.sh.set.get(f'GetControl({raw[0]:#x}):type') or self.sh.set.get('GetControl():type') or casts.get(raw[0]) or casts.get(None) or \
            'CUIControlBase*'

    def variadic(self, fmt, vals):
        out = []
        for kind in re.findall(r'%[-+ 0-9.]*l?([a-zA-Z%])', self.lib.chars(fmt).decode('latin-1')):
            if kind != '%':
                v = vals.pop(0)
                out.append(self.lib.chars(v).decode('latin-1') if kind == 's' else str(_s32(v)))
        return ' | '.join(out)

    def fill(self, key, t, at, how):
        """An out parameter, or a structure returned through memory."""
        if not 0x10000 <= at < 0xFFFFFF00:
            self.bad = at
            return
        in_world = OBJ_LO <= at < OBJ_LO + OBJ_STEP * OBJ_MAX
        if STD_LIST.match(t):                  # nodes {next, previous, value} on both sides; the head is one more
            n = self.sh.number(key + '.count') % 4
            nodes = [self.sh.place(f'{key}.n{i}', '') for i in range(n + 1)]
            for i, node in enumerate(nodes):
                self.touch(node)
                self.store(node, 4, nodes[(i + 1) % (n + 1)])
                self.store(node + 4, 4, nodes[i - 1])
                if i:
                    self.store(node + 8, 4, self.value(f'{key}[{i - 1}]', STD_LIST.match(t)[1], 4))
            at += 4 * (self.side == 'orig')    # behind the allocator
            self.store(at, 4, nodes[0])
            self.store(at + 4, 4, n)
        elif t.endswith('*'):
            self.store(at, 4, self.value(key, t, 4))
        elif t == 'CString':
            self.lib.put(at, self.sh.text(key))
        elif t in POD:
            for j in range(0, POD[t], 4):
                self.store(at + j, 4, self.sh.number(f'{key}.{j}'))
        elif t == 'CResRef':
            data = self.sh.text(key).ljust(8, b'\0')[:8]
            self.store(at, 4, struct.unpack_from('<I', data)[0])
            self.store(at + 4, 4, struct.unpack_from('<I', data, 4)[0])
        elif t in STRUCT_OUTS and self.case.get('structs'):   # a typedef struct: its members like an object's
            for off, name, mt, ou in STRUCT_OUTS[t]:
                at_off = ou if self.side == 'ours' else off
                if mt == 'CString':
                    self.lib.put(at + at_off, self.sh.text(f'{key}.{name}'))
                else:
                    data, maps = self.content(f'{key}.{name}', mt)
                    fwd = maps[0] if maps else {}
                    for e in range(0, len(data) - 3, 4):
                        o = fwd.get(e, e) if self.side == 'ours' else e
                        self.store(at + at_off + o, 4, struct.unpack_from('<I', data, e)[0])
        elif t in SCALARS:
            w = 1 if t in BYTES1 else 2 if t in BYTES2 else 4
            if how == '&' or not in_world:
                self.store(at, w, self.sh.number(key))

    def pointed(self, p, at):
        """The bytes a pointer argument points to: a flat class of ours in the original's
        layout (CASE['pointed'] = ('Callee:parameter', ...); nothing happens without it)."""
        t = p[:-1].strip()
        if t not in headers():
            return '->?'
        top = class_size(t)
        maps = field_maps(t, self.pdb) if self.side == 'ours' else None
        data = bytes(self.m.uc.mem_read(at, maps[2] if maps else top))
        if maps:
            data = bytes(data[maps[0][o]] if maps[0].get(o, o) < len(data) else 0 for o in range(top))
        return '->' + data.hex()

    def show(self, p, vals):
        """One argument as the call stream records it."""
        base = re.sub(r'\bconst\b', '', p).strip()
        v = vals[0] if vals else 0
        if base in BYTES1:
            return hex(v & 0xFF)
        if base in BYTES2:
            return hex(v & 0xFFFF)
        if base == 'CString':
            return f'"{self.chars(v).decode("latin-1")}"'
        if base in ('CString&',):
            return f'"{self.chars(self.lib.u32(v)).decode("latin-1")}"' if p.startswith('const') else self.name(v)
        if base in STRPTR or base == 'char*':
            return f'"{self.lib.chars(v).decode("latin-1")}"' if v else 'NULL'
        if base == 'CResRef':
            return repr(struct.pack('<2I', *vals).split(b'\0')[0])
        if base.endswith(('*', '&')):
            t = base[:-1].strip()
            named = self.name(v)
            if v and p.startswith('const') and t in SCALARS and 0x10000 <= v:
                w = 1 if t in BYTES1 else 2 if t in BYTES2 else 4
                self.touch(v)
                return hex(int.from_bytes(self.m.uc.mem_read(v, w), 'little'))
            if v and t == 'CResRef' and p.startswith('const'):
                self.touch(v)
                return repr(bytes(self.m.uc.mem_read(v, 8)).split(b'\0')[0])
            if v and t in ('CAIObjectType', 'CAIAction') and named == 'stack' and p.startswith('const'):
                import lib_model
                fields = lib_model.ACTION_FIELDS if t == 'CAIAction' else lib_model.AITYPE_FIELDS
                blob = bytes(self.m.uc.mem_read(v, 0xD6 if t == 'CAIAction' else 0x3C))
                return placed(' '.join(lib_model.decode(self.m, blob, fields)))
            if v and t in POD and p.startswith('const') and (named == 'stack' or self.called == 'CImm::sub_7C3020'):      # the exe hands that one copies
                return str(struct.unpack('<%di' % (POD[t] // 4), self.m.uc.mem_read(v, POD[t])))
            return named
        if len(vals) == 1:
            return hex(v)
        if base in ('CAIObjectType', 'CAIAction'):                   # by value: its fields, not the bytes between
            import lib_model
            fields = lib_model.ACTION_FIELDS if base == 'CAIAction' else lib_model.AITYPE_FIELDS
            text = ' '.join(lib_model.decode(self.m, struct.pack(f'<{len(vals)}I', *vals), fields))
            for who in re.findall(r'(\S*)m_nLocationType=[01]\b', text):    # no rectangle: nobody sets it
                text = re.sub(re.escape(who) + r'm_rect=\([^)]*\) ?', '', text)
            return text
        return ','.join(self.name(x) for x in vals)

    # -- imports ---------------------------------------------------------------
    def imports(self):
        for key, slot in self.pe.import_slots().items():
            if '!' not in key:
                continue
            name = key.split('!')[1]
            fn = IMPORTS.get(name)
            k = self.count.setdefault('iat', 0)
            self.count['iat'] += 1
            magic = IAT_LO + 0x10 * k
            self.m.uc.mem_write(slot, struct.pack('<I', magic))
            conv, n, act = fn or (None, 0, None)
            if fn is None:
                def act(_m, _raw, _name=name):
                    raise RuntimeError(f'world: import {_name} has no model')
            else:
                act = (lambda _m, raw, _f=act: _f(self, raw))
            self.m.stubs[magic] = {'name': {'SleepEx': 'Sleep', 'timeGetTime': 'GetTickCount', '__stdio_common_vfprintf': 'fprintf'}.get(name, name), 'conv': 'cdecl', 'nargs': n, 'hook_addr': magic,
                                   'pop': 4 * n if conv == 'S' else 0, 'action': act}
        self.m.uc.mem_map(IAT_LO, 0x10000)
        if self.side == 'ours':                # our platform layer's own copies
            for name, at in platform_functions(self.case['map']).items():
                if name in IMPORTS and at not in self.m.stubs:
                    _c, n, act = IMPORTS[name]
                    self.m.add_stub({'name': {'SleepEx': 'Sleep', 'timeGetTime': 'GetTickCount'}.get(name, name), 'kind': 'code', 'addr': at, 'conv': 'cdecl', 'nargs': n,
                                     'pop': 0, 'action': lambda _m, raw, _f=act: _f(self, raw)})

    # -- the verdict -----------------------------------------------------------
    def outcome(self):
        for call in self.m.calls:              # library calls the case leaves out: a vector's deletes
            if call[0] in (self.case.get('skip') or ()):
                call[3] = True
        plain = self.case.get('plain') or ()   # True, or the labels of the objects that are file images
        cells = []
        for addr in sorted(self.log):
            k = (addr - OBJ_LO) // OBJ_STEP
            if k not in self.made or self.made[k] is None:
                continue
            label, _t, base = self.sh.object(k)
            if label in self.freed or label.startswith('heap#'):
                continue
            first, maps = self.made[k]
            off = addr - base
            now = self.m.uc.mem_read(addr, 1)[0]
            tag = self.log[addr]
            if self.side == 'orig':
                self.sh.wrote.add((label, off))
            # a byte our header leaves out keeps its offset where the original wrote one no member of ours owns
            exe_off = maps[1].get(off, off if (label, off) in self.sh.wrote and off not in owned(maps) else 0x100000 + off) \
                if self.side == 'ours' and maps else off
            parts = self.case['name'].split('::')
            if label.startswith('new#') or label == 'result' or label == 'this' and parts[-1] == parts[-2:][0]:
                # a member our constructor sets to 0 and the original's leaves as the heap gave it
                if self.side == 'orig':
                    self.sh.written.add((label, off))
                elif not now and not tag and (label, exe_off) not in self.sh.written:
                    continue
            if tag and tag[0][:1] in 'i"' and not self.may_point(_t, exe_off - tag[1]):
                tag = None                     # characters that look like an address
            if tag and tag[0] == '""' and (label.startswith('new#') or label == 'this' and parts[-1] == parts[-2:][0]):
                continue                       # a string just made
            if tag and tag[0][:1] == '&' and self.small(_t, exe_off - tag[1]):
                tag = None                     # a byte or a word holds no address
            if plain is True or label in plain and not (tag and tag[0][:7] == 'vtable '):   # a file image: only numbers
                tag = None
            if not tag and 0 <= off < len(first) and first[off] == now:
                continue
            if tag and 0 <= off - tag[1] and off - tag[1] + 4 <= len(first):
                was = struct.unpack_from('<I', first, off - tag[1])[0]
                if self.pointer(was) == tag[0]:
                    continue
            cells.append((label, exe_off, tag[0] if tag and tag[1] == 0 else '.' if tag else now))
        hidden, own = {}, set()
        for label in {c[0] for c in cells}:
            typ = self.sh.types.get(label, '')
            for o, n, t, _p in leaves_of(typ) if typ in headers() else ():
                if n == 0x1C and LISTS.match(t):       # the allocator's two pointers
                    hidden.setdefault(label, set()).update(range(o + 0x10, o + 0x18))
                # a list's vtable has no label in the original; a dead member keeps some base's
                dead = 4 if LISTS.match(t) or t.startswith('CArray<') else 0x20 if t == 'CCriticalSection' else 0
                hidden.setdefault(label, set()).update(range(o, o + dead))
                if t == 'CKeyInfo':                    # what stands after the three bytes of a key
                    hidden[label].update(range(o + 7, o + n, 8))
                own |= {c[2][1:] for c in cells if dead == 0x20 and c[0] == label and o <= c[1] < o + dead
                        and str(c[2]).startswith('&new#')}      # what our lock keeps outside itself
        cells = [c for c in cells if c[1] not in hidden.get(c[0], ()) and c[0] not in own]
        left_out = self.case.get('skip') or ()   # `skip` may name a member too: 'this+0x100e'
        # A skipped byte starts a run of its own: runs merge up to 4 bytes and are keyed at
        # their first, so one reaching over it would carry it under a key the filter below
        # cannot match. That filter then drops the run, i.e. the whole value that starts there.
        cells.sort(key=lambda c: (c[0], c[1]))
        out, i = [], 0
        while i < len(cells):
            label, off, v = cells[i]
            run = [v]
            while i + len(run) < len(cells) and cells[i + len(run)][:2] == (label, off + len(run)) \
                    and f'{label}+{off + len(run):#x}' not in left_out \
                    and len(run) < 4 and isinstance(cells[i + len(run)][2], int) == isinstance(v, int) \
                    and (isinstance(v, int) or cells[i + len(run)][2] == '.'):
                run.append(cells[i + len(run)][2])
            i += len(run)
            val = '%0*x' % (2 * len(run), int.from_bytes(bytes(run), 'little')) if isinstance(v, int) else v
            out.append(f'{label}+{off:#x}={val}')
        return ['changed', [x for x in out if x.split('=')[0] not in left_out] + self.statics_written()]

    def statics_written(self):
        """The static data of our source's labels that changed, by its name."""
        import bisect
        table = data_labels(self.case['map'])[self.side == 'ours']
        every, cells = sorted(table), {}
        for addr, size, _v in self.globals:
            k = bisect.bisect_right(every, addr) - 1
            if k < 0 or addr >= every[k] + table[every[k]][1]:
                self.nameless.add(addr)
                continue
            name, off = table[every[k]][0], addr - every[k]
            if name in (self.case.get('skip') or ()):   # a text buffer that the callees show in full
                continue
            now = bytes(self.m.uc.mem_read(addr, size))
            tag = self.pointer(int.from_bytes(now, 'little')) if size == 4 else None
            if tag:
                cells[name, off] = tag
            for i in range(0 if tag else size):
                if now[i] != self.first.get(addr + i, now[i]):
                    cells[name, off + i] = f'{now[i]:02x}'
        return [f'{n}+{o:#x}={v}' for (n, o), v in sorted(cells.items())]


def _rect(w, at):
    w.touch(at)
    return list(struct.unpack('<4i', w.m.uc.mem_read(at, 16)))


def _put_rect(w, at, r):
    for i, v in enumerate(r):
        w.store(at + 4 * i, 4, v)


def _s32(v):
    return ctypes.c_int32(v).value


def _i_setrect(w, a):
    _put_rect(w, a[0], a[1:5])
    return 1, None


def _i_copyrect(w, a):
    _put_rect(w, a[0], _rect(w, a[1]))
    return 1, None


def _i_intersect(w, a):
    x, y = _rect(w, a[1]), _rect(w, a[2])
    r = [max(x[0], y[0]), max(x[1], y[1]), min(x[2], y[2]), min(x[3], y[3])]
    ok = r[0] < r[2] and r[1] < r[3]
    _put_rect(w, a[0], r if ok else [0] * 4)
    return int(ok), None


def _i_union(w, a):
    full = [r for r in (_rect(w, a[1]), _rect(w, a[2])) if r[0] < r[2] and r[1] < r[3]]
    r = [f(c) for f, c in zip((min, min, max, max), zip(*full))] if full else [0] * 4
    _put_rect(w, a[0], r)
    return int(bool(full)), None


def _i_offset(w, a):
    r = _rect(w, a[0])
    dx, dy = _s32(a[1]), _s32(a[2])
    _put_rect(w, a[0], [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy])
    return 1, None


def _i_inflate(w, a):
    r = _rect(w, a[0])
    dx, dy = _s32(a[1]), _s32(a[2])
    _put_rect(w, a[0], [r[0] - dx, r[1] - dy, r[2] + dx, r[3] + dy])
    return 1, None


def _i_profile(w, a):
    """An ini text: drawn by section and key; the default when it is empty."""
    names = [w.lib.chars(x).decode('latin-1') if x else None for x in (*a[:3], a[5])]
    text = w.sh.text(f'ini<{names[0]}.{names[1]}>') or (names[2] or '').encode('latin-1')
    text = text[:max(a[4] - 1, 0)]
    w.touch(a[3])
    w.lib.write_text(a[3], text)
    return len(text), [*map(str, names), hex(a[4])]


def _i_ptin(w, a):
    r = _rect(w, a[0])
    return int(r[0] <= _s32(a[1]) < r[2] and r[1] <= _s32(a[2]) < r[3]), None


def _i_isempty(w, a):
    r = _rect(w, a[0])
    return int(r[0] >= r[2] or r[1] >= r[3]), None


def _i_quiet(_w, _a):
    return 0, None


def _i_atol(text):
    m = re.match(rb'\s*([-+]?\d+)', text)
    return int(m[1]) if m else 0


def _i_flag(name):
    """A yes/no of Windows: no unless the set says otherwise by `name#n`."""
    return lambda w, _a: (w.sh.set.get(f'{name}#{w.next(name)}', 0), None)


def _i_clip(w, _a):
    """The clipboard's text: `clipboard`, none when the set gives none."""
    text = w.sh.set.get('clipboard')
    if text is None:
        return 0, None
    at = w.sh.place('clipboard', '')
    w.touch(at)
    w.lib.write_text(at, text)
    return at, None


def _i_setclip(w, a):
    """The handle, unless the set says `SetClipboardData#n`: then that (0 = Windows refused the data)."""
    key = f'SetClipboardData#{w.next("SetClipboardData")}'
    return (w.sh.set[key] if key in w.sh.set else a[1], [hex(a[0]), repr(bytes(w.lib.chars(a[1])))])


def _i_strlen(w, a):
    return len(w.lib.chars(a[0])), None


def _i_find(w, a, tag, counter, dflt):
    # The real FindFirstFileA/FindNextFileA fill the caller's WIN32_FIND_DATA
    # (arg 1): dwFileAttributes at +0, cFileName at +0x2c (44: after the two
    # reserved dwords).  A set can provide them
    # per hit as '<tag>#<k>.data' (a str or bytes, NUL-padded to 260) and
    # '<tag>#<k>.attr'; both sides get the same writes.  The bare
    # '<tag>#<k>' pin is the handle / BOOL as before.
    k = w.next(counter)
    data = w.sh.set.get(f'{tag}#{k}.data')
    if data:
        b = data if isinstance(data, bytes) else data.encode()
        w.m.uc.mem_write(a[1] + 0x2C, b + b'\0' * (260 - len(b)))
    attr = w.sh.set.get(f'{tag}#{k}.attr')
    if attr is not None:
        w.m.uc.mem_write(a[1], struct.pack('<I', attr))
    return w.sh.set.get(f'{tag}#{k}', dflt)


def _i_fread(w, a):
    # The real fread fills the caller's buffer (arg 0) with the file bytes a
    # set provides as 'fread#<k>.data' (a str or bytes) and returns the FULL
    # ITEMS read, as fread does; a set without data reads an empty file (0).
    # Same writes on both sides, like the find stubs above.
    k = w.next('fread')
    data = w.sh.set.get(f'fread#{k}.data')
    if data:
        b = data if isinstance(data, bytes) else data.encode()
        want = min(len(b), max(0, _s32(a[1])) * max(0, _s32(a[2])))
        if want:
            w.m.uc.mem_write(a[0], b[:want])
        return want // max(1, _s32(a[1])), None
    return 0, None


IMPORTS = {
    # dynamic_cast: a made-up object is of the class the function asks for
    '__RTDynamicCast': ('C', 5, lambda _m, raw: (raw[0], None)),
    'SetRect': ('S', 5, _i_setrect), 'CopyRect': ('S', 2, _i_copyrect),
    'SetRectEmpty': ('S', 1, lambda w, a: (_put_rect(w, a[0], [0] * 4), (1, None))[1]),
    'UnionRect': ('S', 3, _i_union),
    'IntersectRect': ('S', 3, _i_intersect), 'OffsetRect': ('S', 3, _i_offset),
    'PtInRect': ('S', 3, _i_ptin), 'IsRectEmpty': ('S', 1, _i_isempty),
    'EqualRect': ('S', 2, lambda w, a: (int(_rect(w, a[0]) == _rect(w, a[1])), None)),
    '_Mtx_lock': ('C', 1, _i_quiet), '_Mtx_unlock': ('C', 1, _i_quiet),
    'InterlockedIncrement': ('S', 1, _i_quiet), 'InterlockedDecrement': ('S', 1, _i_quiet),
    'memset': ('C', 3, lambda w, a: w.reached(a[0]).c_memset(w.m, a)),
    'memcpy': ('C', 3, lambda w, a: w.reached(a[0], a[1]).c_memcpy(w.m, a)),
    'memmove': ('C', 3, lambda w, a: w.reached(a[0], a[1]).c_memcpy(w.m, a)),
    'strlen': ('C', 1, _i_strlen),
    'IsProcessorFeaturePresent': ('S', 1, lambda w, a: (0, None)),   # CRT: no feature, plain path
    'SetUnhandledExceptionFilter': ('S', 1, lambda w, a: (0, None)),   # CRT: no filter, default handler
    'UnhandledExceptionFilter': ('S', 1, lambda w, a: (0, None)),   # CRT: continue search, default handler
    'strncpy': ('C', 3, lambda w, a: w.lib.c_strncpy(w.m, a)),
    'strncmp': ('C', 3, lambda w, a: w.lib.c_strncmp(w.m, a)),
    'strtol': ('C', 3, lambda w, a: w.lib.c_strtol(w.m, a)),
    '_strnicmp': ('C', 3, lambda w, a: w.lib.c_strnicmp(w.m, a)),
    '_stricmp': ('C', 2, lambda w, a: w.lib.c_stricmp(w.m, a)),
    'fputs': ('C', 2, lambda w, a: (0, ['"' + w.lib.chars(a[0]).decode('latin-1') + '"', w.name(a[1])])),
    'fopen': ('C', 2, lambda w, a: (0x0F11E000, ['"' + w.lib.chars(x).decode('latin-1') + '"' for x in a[:2]])),
    'fread': ('C', 4, _i_fread),
    'fprintf': ('C', 12, lambda w, a: _i_fprintf(w, a[0], a[1], iter(a[2:]).__next__)),
    '__stdio_common_vfprintf': ('C', 6, lambda w, a: _i_fprintf(
        w, a[2], a[3], iter(w.lib.u32(a[5] + 4 * i) for i in range(16)).__next__)),
    'atol': ('C', 1, lambda w, a: (_i_atol(w.lib.chars(a[0])), None)),
    'atoi': ('C', 1, lambda w, a: (_i_atol(w.lib.chars(a[0])), None)),
    'sprintf': ('C', 16, lambda w, a: _i_sprintf(w, a)),
    '__stdio_common_vsprintf': ('C', 7, lambda w, a: _i_vsprintf(w, a)),
    'rand': ('C', 0, lambda w, a: (w.sh.number(f'rand#{w.next("rand")}') & 0x7FFF, None)),
    'iwd2r_rand': ('C', 0, lambda w, a: (w.sh.number(f'rand#{w.next("rand")}') & 0x7FFF, None)),
    'FindFirstFileA': ('S', 2, lambda w, a: (_i_find(w, a, 'FindFirstFileA', 'find', 0xFFFFFFFF), None)),
    'FindNextFileA': ('S', 2, lambda w, a: (_i_find(w, a, 'FindNextFileA', 'findnext', 0), None)), 'FindClose': ('S', 1, _i_quiet),
    'HeapFree': ('S', 3, _i_quiet), 'free': ('C', 1, _i_quiet),
    'ReleaseSemaphore': ('S', 3, lambda w, a: (1, [a[1]])), 'WaitForSingleObject': ('S', 2, lambda w, a: (0, None)),
    'SetThreadPriority': ('S', 2, lambda w, a: (1, [_s32(a[1])])), 'GetCurrentThread': ('S', 0, lambda w, a: (0xFFFFFFFE, None)),
    'SetEvent': ('S', 1, lambda w, a: (1, None)), 'ResetEvent': ('S', 1, lambda w, a: (1, None)),
    'strnlen': ('C', 2, lambda w, a: (min(len(w.lib.chars(a[0])), a[1]), None)),
    'wsprintfA': ('C', 16, lambda w, a: _i_sprintf(w, a)), 'InterlockedExchange': ('S', 2, lambda w, a: _i_exchange(w, a)),
    'GetFullPathNameA': ('S', 4, lambda w, a: _i_fullpath(w, a)),
    'InitializeCriticalSection': ('S', 1, _i_quiet), 'DeleteCriticalSection': ('S', 1, _i_quiet),
    'EnterCriticalSection': ('S', 1, _i_quiet), 'LeaveCriticalSection': ('S', 1, _i_quiet),
    'AcquireSRWLockExclusive': ('S', 1, _i_quiet), 'ReleaseSRWLockExclusive': ('S', 1, _i_quiet),   # our CRT's TSS uses the SRW path
    '_register_onexit_function': ('C', 2, lambda w, a: (0, None)),   # a function-local static's destructor, called once at exit
    'SleepConditionVariableSRW': ('S', 4, lambda w, a: (1, None)), 'WakeAllConditionVariable': ('S', 1, _i_quiet),
    'lstrcpynA': ('S', 3, lambda w, a: _i_lstrcpyn(w, a)),
    '_libm_sse2_cos_precise': ('C', 0, lambda w, a: _i_sse(w, 'cos')), '_libm_sse2_sin_precise': ('C', 0, lambda w, a: _i_sse(w, 'sin')),
    '_libm_sse2_sqrt_precise': ('C', 0, lambda w, a: _i_sse(w, 'sqrt')), '_libm_sse2_atan_precise': ('C', 0, lambda w, a: _i_sse(w, 'atan')),
    'fclose': ('C', 1, lambda w, a: (0, [w.name(a[0])])),
    'getenv': ('C', 1, lambda w, a: (0, None)),
    'GetPrivateProfileIntA': ('S', 4, lambda w, a: (w.sh.number('ini<%s>' % '.'.join(w.lib.chars(x).decode('latin-1') for x in a[:2])),
                                                    [w.lib.chars(a[0]).decode('latin-1'), w.lib.chars(a[1]).decode('latin-1'), hex(a[2])])),
    'Sleep': ('S', 1, lambda w, a: (0, [hex(a[0])])), 'SleepEx': ('S', 2, lambda w, a: (0, [hex(a[0])])),   # ours sleeps by SleepEx
    'strpbrk': ('C', 2, lambda w, a: (next((a[0] + i for i, c in enumerate(w.lib.chars(a[0])) if c in w.lib.chars(a[1])), 0), None)),
    'CloseHandle': ('S', 1, _i_quiet), 'IsDBCSLeadByte': ('S', 1, _i_flag('IsDBCSLeadByte')),
    'OpenClipboard': ('S', 1, _i_flag('OpenClipboard')), 'CloseClipboard': ('S', 0, lambda w, a: (1, [])),
    'GetClipboardData': ('S', 1, _i_clip), 'SetClipboardData': ('S', 2, _i_setclip),
    'GlobalAlloc': ('S', 2, lambda w, a: (w.sh.place(f'global#{w.next("global")}', ''), [hex(a[0]), hex(a[1])])),
    'GlobalLock': ('S', 1, lambda w, a: (a[0], None)), 'GlobalUnlock': ('S', 1, _i_quiet), 'GlobalFree': ('S', 1, lambda w, a: (0, [])),
    'malloc': ('C', 1, lambda w, a: (w.sh.place(f'heap#{w.next("heap")}', ''), None)),   # our strings' buffers
    'realloc': ('C', 2, lambda w, a: (w.sh.place(f'heap#{w.next("heap")}', ''), None)),
    'HeapReAlloc': ('S', 4, lambda w, a: (w.sh.place(f'heap#{w.next("heap")}', ''), None)),
    'TlsGetValue': ('C', 1, lambda w, a: (0x15080000, None)),   # the CRT's errno slot
    'TlsSetValue': ('C', 2, _i_quiet),
    '_Mtx_trylock': ('C', 1, lambda w, a: (1, None)),
    'CreateFileA': ('S', 7, lambda w, a: (0xFFFFFFFF, None)),   # INVALID_HANDLE_VALUE: no real files
    # our CRT is static too; errno/console support calls of its read/write/tell
    'SetLastError': ('S', 1, _i_quiet), 'GetLastError': ('S', 0, _i_quiet),
    'GetFileType': ('S', 1, _i_quiet), 'GetConsoleMode': ('S', 2, _i_quiet),
    # UCRT file functions ours imports; no real files exist -> -1 like the exe's own CRT
    '_open': ('C', 2, lambda w, a: (0xFFFFFFFF, None)), '_close': ('C', 1, lambda w, a: (0xFFFFFFFF, None)),
    '_write': ('C', 3, lambda w, a: (0xFFFFFFFF, None)), '_read': ('C', 3, lambda w, a: (0xFFFFFFFF, None)),
    '_lseek': ('C', 3, lambda w, a: (0xFFFFFFFF, None)), '_tell': ('C', 1, lambda w, a: (0xFFFFFFFF, None)),
    'HeapAlloc': ('S', 3, lambda w, a: (w.sh.place(f'heap#{w.next("heap")}', ''), None)),
    'GetProcessHeap': ('S', 0, lambda w, a: (1, None)),
    'GetTickCount': ('S', 0, lambda w, a: (w.sh.number(f'GetTickCount#{w.next("GetTickCount")}') & 0xFFFFFFFF, None)),
    'timeGetTime': ('S', 0, lambda w, a: (w.sh.number(f'GetTickCount#{w.next("GetTickCount")}') & 0xFFFFFFFF, None)),      # the same clock
    'GetSystemDefaultLangID': ('S', 0, lambda w, a: (w.sh.number(f'GetSystemDefaultLangID#{w.next("GetSystemDefaultLangID")}') & 0xFFFF, None)),
    'InflateRect': ('S', 3, _i_inflate), 'InvalidateRect': ('S', 3, _i_quiet),
    'GetPrivateProfileStringA': ('S', 6, _i_profile),
    'abs': ('C', 1, lambda w, a: (abs(_s32(a[0])), None)),
    'GetCurrentThreadId': ('S', 0, lambda w, a: (1, None)),
    'WritePrivateProfileStringA': ('S', 4, lambda w, a: (1, [w.lib.chars(x) if x else None for x in a])),
    '__stdio_common_vsscanf': ('C', 7, lambda w, a: _i_sscanf(w, (a[2], a[4], *(w.lib.u32(a[6] + 4 * i) for i in range(4))))),
    'sscanf': ('C', 6, lambda w, a: _i_sscanf(w, a)),
}

# lookups without an effect: not recorded, answered by receiver and arguments
PURE = {'CInfGame::GetSpellcasterIndex': True, 'CItem::GetMaxStackable': True, 'CItem::GetItemType': True, 'CItem::GetFlagsFile': True,
        'CUIManager::GetPanel': True, 'CUIPanel::GetControl': 'control'}

# virtuals that only read a member, which `real` may name
GETTERS = {'CGameObject::GetPos': 0x41E1E0, 'CGameObject::GetObjectType': 0x45B680}

# references our source does not call const, though the callee only reads them
IN_ONLY = {('CInfinity::FXPrep', 0), ('CInfinity::FXLock', 0)}

# parameters the original declares otherwise than ours: {(name, index): its type}
EXE_PARAMS = {('CGameSprite::SetResRef', 0): 'CString', ('CGameSprite::DropItemFromBag', 0): 'const CString&',
              ('CInfGame::ImportCharacter', 0): 'CString'}

# typedef structs the headers do not describe: {(name): ((exe offset, member, type, ours offset), ...)}
# in a case with structs=True each member is planted like an object (off by
# default: it changes what the earlier cases saw), exe offsets for the original and the
# PDB's for ours; members from src (CStrRes.h); STR_RES exe cSound at +0x4
# (Fetch arg written at 0x5c2c3f/0x5c2c5e, SetChannel this 0x5c2cb7, exe
# gate 0x5c2c88 reads strRes+0xC = cSound.pRes)
STRUCT_OUTS = {'STR_RES': ((0x0, 'szText', 'CString', 0x0), (0x4, 'cSound', 'CSound', 0x4))}

# arguments our source passes as `const unsigned int&` of which the original
# reads one byte (0x726125, 0x724E7A); its callers set only that byte
BYTE_REFS = {('CGameSpriteGroupedSpellList::sub_726060', 3), ('CGameSprite::RemoveSong', 1), ('CGameSprite::RemoveInnateSpell', 1),
             ('CGameSprite::RemoveDomainSpell', 2),
             ('CGameSpriteGroupedSpellList::sub_7260B0', 3), ('CGameSprite::RemoveKnownSpell', 3),
             ('CGameSpriteGroupedSpellList::Remove', 3)}

# one function of the original, several of the same body in ours
TWINS = {0x77F190: ('CResBitmap::Release',), 0x4022B0: ('CRes::Release',), 0x401BA0: ('CRes::Release',),
         0x61D0E0: ('CUIControlButtonCharacterPortrait::SetPortrait',),
         # 0x7ACD60 is one shared setter in the exe (mov eax,[esp+4]; mov [ecx+0x28],eax;
         # ret 4): CVidImage::SetTintColor (CUIControlButton::Render 0x4D52AE/0x4D52CA call it
         # on the CVidImage base [esi+0x142] of m_cVidFont with RGB(180,180,180)/RGB(80,80,80))
         # AND CAIObjectType::SetRadius (the script parser 0x41D3C0 calls it at 0x41DA60 on the
         # local object with the sscanf'd third value).  Ours compiles the two roles as two
         # functions; the sig DB (labelled(), first definition wins) binds the address to
         # CAIObjectType::SetRadius, so ours' CVidImage::SetTintColor needs a twin stub to keep
         # the call lanes aligned.
         0x7ACD60: ('CVidImage::SetTintColor',)}


VT_SEEN = {}
# vtables of the original whose slots do not tell the class
EXE_VTABLES = {                                # the messages by their type and subtype (slots 8 and 12)
    0x847B24: 'CMessageAddAction', 0x847B40: 'CMessageMoveGlobal', 0x847B9C: 'CMessageStopActions',
    0x847BB8: 'CMessageSetTrigger', 0x847BD4: 'CMessageStopFollow', 0x847BF0: 'CMessageStartFollow',
    0x848230: 'CMessageDisplayText', 0x84824C: 'CMessageDisplayTextRef', 0x848724: 'CMessageFloatText',
    0x848740: 'CMessageFamiliarAdd', 0x84875C: 'CMessageStartTextScreen', 0x848778: 'CMessageCutSceneModeStatus',
    0x848794: 'CMessageVerbalConstant', 0x8487B0: 'CMessageSetActive', 0x8487CC: 'CMessageAddEffect',
    0x848810: 'CMessageSetAreaExplored', 0x84882C: 'CMessageSetVariable', 0x848870: 'CMessageEndGame',
    0x84888C: 'CMessageSaveGame', 0x8488A8: 'CMessageScreenShake', 0x8488C4: 'CMessageSetSequence',
    0x8488E0: 'CMessage90', 0x8488FC: 'CMessage92', 0x848918: 'CMessageToggleInterface',
    0x848934: 'CMessageSetAreaType', 0x848950: 'CMessageSetAreaRestEncounter', 0x84896C: 'CMessageChangeStat',
    0x848998: 'CMessageSetLastObject', 0x8489B4: 'CMessageInsertAction', 0x8489D0: 'CMessageUpdateReaction',
    0x848B5C: 'CMessage112', 0x848B78: 'CMessageStartScroll', 0x848B94: 'CMessageSetInCutScene',
    0x848BB0: 'CMessageInsertResponse', 0x848BCC: 'CMessageClearActions', 0x848BE8: 'CMessageAddItem',
    0x848C04: 'CMessageRemoveItem', 0x848C20: 'CMessagePartyGold', 0x848C3C: 'CMessageTriggerStatus',
    0x848C58: 'CMessageDoorOpen', 0x848C74: 'CMessageUnlock', 0x848C90: 'CMessageSetForceActionPick',
    0x848CAC: 'CMessageMoveGlobal', 0x848CC8: 'CMessageFadeColor', 0x848CE4: 'CMessageSpawnPtActivate',
    0x848D00: 'CMessageSpawnPtSpawn', 0x848D1C: 'CMessageStaticStart', 0x848DE4: 'CMessageStartCombatMusic',
    0x848EF0: 'CMessageContainerStatus', 0x848F0C: 'CMessageSetDrawPoly', 0x848F28: 'CMessageStoreRelease',
    0x848F44: 'CMessageStoreRemoveItem', 0x848F60: 'CMessageContainerAddItem', 0x848F7C: 'CMessageStoreDemand',
    0x848FA8: 'CMessageSetProtagonist', 0x849018: 'CMessageEnterDialog', 0x849040: 'CMessageRemoveReplies',
    0x84905C: 'CMessagePickedDialogResponse', 0x849078: 'CMessageSetDialogWait',
    0x849094: 'CMessageSetCommandPause', 0x849170: 'CMessageDisplayTextRefSend', 0x84918C: 'CMessagePlaySoundRef',
    0x84C348: 'CMessagePlaySound', 0x84C370: 'CMessageVisualEffect', 0x84C38C: 'CMessage96',
    0x84C3A8: 'CMessage89', 0x84C3C4: 'CMessageVisibilityMapMove', 0x84C404: 'CMessageSpriteDeath',
    0x84C430: 'CMessageSetDialogResRef', 0x84C44C: 'CMessageDropPath', 0x84C468: 'CMessageAnimationChange',
    0x84CFFC: 'CMessage83', 0x84D018: 'CMessageSetPath', 0x84D034: 'CMessageSpriteUpdate',
    0x84D050: 'CMessageChangeDirection', 0x84D06C: 'CMessageClearDialogActions',
    0x84D088: 'CMessageClearGroupSlot', 0x84D0A4: 'CMessageClearTriggers', 0x84D0C0: 'CMessageColorChange',
    0x84D0DC: 'CMessageColorReset', 0x84D0F8: 'CMessageEnterDialogMode', 0x84D114: 'CMessageEnterStoreMode',
    0x84D130: 'CMessageEscapeArea', 0x84D14C: 'CMessageStopEscapeArea', 0x84D168: 'CMessageExitDialogMode',
    0x84D184: 'CMessageExitStoreMode', 0x84D1A0: 'CMessageFamiliarRemoveResRef', 0x84D1BC: 'CMessageLeaveParty',
    0x84D1D8: 'CMessageLoadDialog', 0x84D1F4: 'CMessageReputationChange', 0x84D210: 'CMessageSetAISpeed',
    0x84D22C: 'CMessageSetCurrentActionId', 0x84D248: 'CMessageSetDirection', 0x84D264: 'CMessageSetHappiness',
    0x84D280: 'CMessageSetLastAttacker', 0x84D29C: 'CMessageSetNumTimesTalkedTo', 0x84D2B8: 'CMessage51',
    0x84D2D4: 'CMessageSpritePetrify', 0x84D2F0: 'CMessageStoreAddItem', 0x84D30C: 'CMessage84',
    0x84D328: 'CMessageProjectileTrailingVFX', 0x84D344: 'CMessageSetTimeStop', 0x84D360: 'CMessageAddSummonLink',
    0x84D37C: 'CMessage95', 0x84D398: 'CMessage97', 0x84D3B4: 'CMessageChapterDone', 0x84D3D0: 'CMessage101',
    0x84D3EC: 'CMessage103', 0x84D408: 'CMessage120', 0x84D424: 'CMessage107', 0x84D440: 'CMessageStoreMarkup',
    0x84D45C: 'CMessage117', 0x84D484: 'CMessageColorUpdate', 0x84D4A0: 'CMessageContainerItems',
    0x84D4BC: 'CMessageDoorStatus', 0x84D4D8: 'CMessageFireProjectile',
    0x84D4F4: 'CMessageSpellHitEffectSecondaryProjectile', 0x84D510: 'CMessageSpriteEquipment',
    0x84D52C: 'CMessageWeaponImmumityUpdate', 0x84D564: 'CMessageGroup', 0x85C054: 'CGameButtonList',
    0x85FB60: 'CStringList'
}


def placed(text):
    """A decoded action or object type without the places its location type
    leaves unset: a point has a centre and a radius, a rectangle a rectangle
    (0x40B6E0)."""
    for who, kind in re.findall(r'(\S*)m_nLocationType=(-?\d+)', text):
        for f in () if kind == '1' else (r'm_ptCenter=\([^)]*\)', r'm_nRadius=\S+'):
            text = re.sub(r'(?<!\S)' + re.escape(who) + f + ' ?', '', text)
        if kind != '2':
            text = re.sub(r'(?<!\S)' + re.escape(who) + r'm_rect=\([^)]*\) ?', '', text)
    return text.strip()


OWNED = {}


def owned(maps):
    """The exe bytes some byte of our layout stands for."""
    if id(maps) not in OWNED:
        OWNED[id(maps)] = (maps, set(maps[1].values()))
    return OWNED[id(maps)][1]


@memo
def constructed(path):
    """{vtable of the original: class}: what each labelled constructor stores last."""
    md, read = exe_code(path)
    out = {}
    for va, sig in sorted(labelled().items()):
        if not sig.cls or sig.name.split('::')[-1] != sig.cls.split('::')[-1] or not is_virtual(sig.cls):
            continue                           # without a vtable of its own the first word is its first member's
        last, this = None, {'ecx'}             # the registers that hold the object, not a member
        for ins in md.disasm(read(va, extent(va)), va):
            m = re.fullmatch(r'dword ptr \[(e..)\], (0x[0-9a-f]+)', ins.op_str) if ins.mnemonic == 'mov' else None
            m = m if m and m[1] in this else None
            to = ins.op_str.split(', ')
            if ins.mnemonic == 'mov' and to[-1] in this and len(to[0]) == 3:
                this.add(to[0])
            elif ins.mnemonic not in ('push', 'cmp', 'test'):
                this.discard(to[0])
            if ins.mnemonic == 'call':
                this -= {'eax', 'ecx', 'edx'}
            if m and 0x847000 <= int(m[2], 16) < 0x8A6000 and int(m[2], 16) % 4 == 0 and \
                    0x401000 <= struct.unpack('<I', read(int(m[2], 16), 4))[0] < 0x847000:
                last = int(m[2], 16)
            if ins.mnemonic == 'ret':
                break
        if last:
            out.setdefault(last, sig.cls)
    for va, sig in sorted(labelled().items()):     # an inlined constructor: what the class's Copy makes
        if sig.cls and sig.name == sig.cls + '::Copy' and sig.cls not in out.values():
            made = [int(m[1], 16) for ins in md.disasm(read(va, extent(va)), va) if ins.mnemonic == 'mov'
                    and (m := re.fullmatch(r'dword ptr \[e..\], (0x84[0-9a-f]{4}|0x85[0-9a-f]{4})', ins.op_str))]
            if made and made[-1] >= 0x847000 and made[-1] % 4 == 0:
                out.setdefault(made[-1], sig.cls)
    return out


def vtable_class(pe, va, map_path):
    """The class whose vtable stands at va: by our map, or in the original by
    the labels of the functions in its slots."""
    if (map_path, va) in VT_SEEN:
        return VT_SEEN[map_path, va]
    name = None if map_path else EXE_VTABLES.get(va)
    if name:
        pass
    elif map_path:
        if (map_path, None) not in VT_SEEN:
            VT_SEEN[map_path, None] = {0x400000 + a: k[4:-5] for k, a in _publics(map_path).items()
                                       if k.startswith('??_7') and k.endswith('@@6B@')}
        name = VT_SEEN[map_path, None].get(va)
        if name and name.startswith('?$C'):    # MFC's list and array templates: no name in the original
            name = None
    elif va in constructed(str(pe.path)):
        name = constructed(str(pe.path))[va]
    elif va % 4 == 0 and va >= 0x847000:
        votes = {}
        for i in range(60):
            if i == 8 and any(votes.values()):
                break                          # the next class's vtable may follow
            try:
                at = pe.foff(va - 0x400000 + 4 * i)
                fn = struct.unpack_from('<I', pe.data, at)[0]
                if fn % 16 or not 0x401000 <= fn < 0x847000 or \
                        pe.data[pe.foff(fn - 0x400001)] not in (0x90, 0xC3, 0xCC):
                    break
            except Exception:
                break
            sig = labelled().get(fn) if isinstance(labelled(), dict) else None
            cls = (sig or '').rpartition('::')[0] if isinstance(sig, str) else getattr(sig, 'cls', None)
            if cls:
                votes[cls] = votes.get(cls, 0) + 1
            elif i == 0 and not votes:
                votes[''] = 0

        def depth(c):
            r = headers().get(c)
            return 1 + max([depth(b) for b in r['bases']] or [0]) if r else 0

        def line(c):
            r = headers().get(c)
            return {c}.union(*(line(b) for b in r['bases'])) if r else {c}
        if votes:                              # the class most slots name, or one derived from it
            top = max(votes, key=lambda c: votes[c])
            name = max((c for c in votes if top in line(c)), key=depth) or '?'
    VT_SEEN[map_path, va] = name
    return name


@memo
def platform_functions(map_path):
    out = {}
    for dec, rva in _publics(map_path).items():
        m = re.match(r'\?(\w+)@@YA', dec)
        if m:
            out.setdefault(m[1], 0x400000 + rva)
    return out


def _i_sprintf(w, a):
    text = w.lib._formatted(w.lib.chars(a[1]), iter(a[2:]).__next__)
    w.lib.write_text(a[0], text)
    return len(text), None


def _i_sscanf(w, a):                           # numbers only
    text, n = w.lib.chars(a[0]).decode('latin-1'), 0
    for kind in re.findall(r'%l?([du])', w.lib.chars(a[1]).decode('latin-1')):
        m = re.match(r'\s*([-+]?\d+)', text)
        if not m:
            break
        w.touch(a[2 + n])
        w.store(a[2 + n], 4, int(m[1]) & 0xFFFFFFFF)
        text, n = text[m.end():], n + 1
    return n, None


def _i_lstrcpyn(w, a):
    w.lib.write_text(a[0], w.lib.chars(a[1])[:max(0, a[2] - 1)])
    return a[0], None


def _i_strpbrk(w, a):
    text, stop = w.lib.chars(a[0]), w.lib.chars(a[1])
    hit = next((i for i, c in enumerate(text) if c in stop), None)
    return 0 if hit is None else a[0] + hit, None


def _i_sse(w, name):                           # the argument and the result are in xmm0
    import math
    from unicorn.x86_const import UC_X86_REG_XMM0
    x = w.m.uc.reg_read(UC_X86_REG_XMM0)
    v = struct.unpack('<d', (x & (1 << 64) - 1).to_bytes(8, 'little'))[0]
    try:
        out = struct.pack('<d', getattr(math, name)(v))
    except ValueError:                         # sqrt of a negative: the library's quiet NaN
        out = struct.pack('<Q', 0xFFF8000000000000)
    w.m.uc.reg_write(UC_X86_REG_XMM0, x >> 64 << 64 | int.from_bytes(out, 'little'))
    return 0, None


def _i_exchange(w, a):
    old = w.lib.u32(a[0])
    w.touch(a[0])
    w.m.uc.mem_write(a[0], struct.pack('<I', a[1] & 0xFFFFFFFF))
    return old, None


def _i_fullpath(w, a):                         # name, size, buffer, where the file name starts
    text = b'C:\\GAME\\' + w.lib.chars(a[0]).lstrip(b'.\\')
    w.touch(a[2])
    w.m.uc.mem_write(a[2], text + b'\0')
    if a[3]:
        w.touch(a[3])
        w.m.uc.mem_write(a[3], struct.pack('<I', a[2] + text.rfind(b'\\') + 1))
    return len(text), [text[8:], a[1]]


def _i_vsprintf(w, a):                         # (options, 64 bits), buffer, size, format, locale, va_list
    va = a[6]
    text = w.lib._formatted(w.lib.chars(a[4]), iter(w.lib.u32(va + 4 * i) for i in range(16)).__next__)
    w.lib.write_text(a[2], text)
    return len(text), None


def _i_fprintf(w, file, fmt, args):
    text = w.lib._formatted(w.lib.chars(fmt), args)
    return len(text), ['"' + text.decode('latin-1') + '"', w.name(file)]


@memo
def body_of(va):
    for path in sorted(SRC.glob('*.cpp')):
        m = re.search(r'^// 0x%06X\n(.*?)^}' % va, path.read_text(errors='replace'), re.M | re.S)
        if m:
            return m[1]
    return ''


@memo
def control_casts(va):
    """{control id or None for any: class pointer} from our function's casts."""
    out, kinds = {}, []
    for cls, arg in re.findall(r'static_cast<(\w+\*)>\([^;]*?GetControl\(([^;]*?)\)\)', body_of(va)):
        kinds.append(cls)
        if re.fullmatch(r'-?\d+|0x[0-9A-Fa-f]+', arg):
            out.setdefault(int(arg, 0) & 0xFFFFFFFF, cls)
    if kinds:
        rest = [k for k in kinds if k not in out.values()] or kinds
        out[None] = max(rest, key=rest.count)
    return out


PANEL_ID = re.compile(r'\.Get(?:Panel|Control)\((0x[0-9a-f]+)\)\.m_nID$')

# our code reads the member where the original asks the virtual getter
RUN_VIRTUAL = re.compile(r'::(GetSelectedCharacter|GetManager)$')

# the original's own copies of C library functions
EXE_CRT = {0x7E8160: 'rand', 0x7E8973: 'fputs', 0x7E7B03: 'atol', 0x7E7B99: 'sscanf', 0x7E8317: 'sprintf', 0x7E7B8E: 'atol',
           0x7E9772: 'malloc', 0x7EA296: 'realloc',   # music/sound.cpp defaultMalloc/defaultRealloc thunks
           0x7FA5A2: '_tell', 0x7F0A45: '_lseek', 0x7F0659: '_write', 0x7F0DE8: '_read',
           0x7F5436: '_open', 0x7F01BB: '_close',   # soundOpenData/soundWriteData/... CRT thunks
           0x7E8AAB: 'fopen', 0x7E89C1: 'fprintf', 0x7E89FD: 'fclose',
           0x7E9572: 'fread'}   # the exe's own fread: GetImportCharacters 0x5c3401 calls it

# RemoveAt of the original's CList templates (0x7fb689 is the CStringList
# instantiation: same relink, then the out-of-line FreeNode 0x7fb545, whose
# node recycling ours' compat list does not keep)
LIST_REMOVE_AT = (0x727D50, 0x7FB3E3, 0x7FB689)  # 0x7FB3E3 = CList::RemoveAt (CTypedPtrList<CPtrList,int*>) used by CInfGame::m_lstGlobalCreatures

# empty functions of the original that the linker folded with others of the
# same shape (destroying a vector's plain elements ends in one of these)
EMPTY = {0x448630, 0x778900}

# value classes whose constructors and copies run for real
REAL = re.compile(r'^(CResRef::.*|CAIObjectType::(CAIObjectType|~CAIObjectType|Set|operator=|GetName|SetName)|'
                  r'CAIAction::(CAIAction|~CAIAction|operator=)|\w+::GetTopPopup|CUIManager::KillCapture|'
                  r'CBaldurChitin::Get\w+)$')

# BYTE results where 0 is success; the object is only there then
ERROR_CODES = {'CGameObjectArray::' + n for n in
               ('GetShare', 'GetDeny', 'GetReadLock', 'GetDenyRead', 'GetObjectPtr', 'GetSharePtr')}


@memo
def _publics(map_path):
    import truth
    return truth.parse_map(Path(map_path).read_text(errors='replace'))


@memo
def extent(va):
    """Room up to the next labelled function: no callee is longer."""
    import bisect
    every = sorted(labelled())
    k = bisect.bisect_right(every, va)
    return min(every[k] - va, 0x800) if k < len(every) else 0x800


@memo
def by_address(map_path):
    out, table = {}, demangled(map_path)
    for name, rows in our_functions(map_path).items():
        for addr, params, _t, dec, ret in rows:
            raw = split_args(re.match(r'^.*?__\w+\s+.*?\((.*)\)(?: const)?(?: \w+)*$', table[dec][1])[1])
            params = [('const ' if t[-1:] in '*&' and 'const' in p.split() else '') + t
                      for p, t in zip(raw, params)]
            ret = _canon(ret.replace('virtual', '').replace('static', ''))
            out.setdefault(addr, (name, params, ret))
    return out


@memo
def direct_calls(path, va, size):
    md, read = exe_code(path)
    out, at, end = [], va, va + size
    while at < end:
        last = at
        for ins in md.disasm(read(at, end - at), at):
            last = ins.address + ins.size
            if ins.mnemonic in ('call', 'jmp') and re.fullmatch(r'0x[0-9a-f]+', ins.op_str):
                to = int(ins.op_str, 16)
                if (ins.mnemonic == 'call' or not va <= to < end) and to not in out:
                    out.append(to)
        at = last if last > at else at + 1
        if at < end:
            at += 1
    return out


@memo
def immediates(path, va, size):
    md, read = exe_code(path)
    out, at, end = set(), va, va + size
    while at < end:
        last = at
        for ins in md.disasm(read(at, end - at), at):
            last = ins.address + ins.size
            if ins.mnemonic in ('cmp', 'sub', 'add', 'test', 'and'):
                m = re.search(r', (-?0x[0-9a-f]+|-?\d+)$', ins.op_str)
                if m and 'esp' not in ins.op_str:
                    v = int(m[1], 0)
                    out |= {v & 0xFFFFFFFF, (v + 1) & 0xFFFFFFFF, (v - 1) & 0xFFFFFFFF}
        at = last + 1 if last > at else at + 1
    return tuple(sorted(v for v in out if v < 0x10000 or v > 0xFFFF0000))


# ------------------------------------------------------------------ the case

def case(exe, size, cls, name, ours=None, **more):
    """The CASE table of one function; its signature is the label's in src/."""
    out = {'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ours or name,
           'size': size, 'convention': 'thiscall' if cls else 'cdecl', 'this_class': None,
           'object': cls, 'this_size': 4 if cls else 0, 'members': (), 'field_mapped': False, 'vptr_norm': False,
           'extra': {'chitin_orig': 0x8CF6DC,
                     'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
                     'base_orig': 0x8CF6D8, 'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
           'returns': 'void'}
    out.update(more)
    return out


_NOW = {}


def build(table, side, inp, pe, addrs, ctx):
    """One side of one set.  The original is run once beforehand to find the
    dwords it uses as pointers that no declaration names (Shared.fix)."""
    if 'cls' in inp:
        table = dict(table, object=inp['cls'])
        addrs = dict(addrs, **{side: overrider(table, side, pe, ctx)})
    if side == 'orig':
        shared = settle(table, inp, pe, addrs, ctx)
        _NOW['shared'] = shared
    return assemble(table, side, inp, pe, addrs, ctx, _NOW['shared'])[0]


def overrider(table, side, pe, ctx):
    """What stands in the vtable slot CASE['slot'] of the set's class ('cls').
    One body of the original serves many classes; a set per class shows that
    ours runs the same one, whoever declares it."""
    cls = table['object']
    if side == 'orig':
        vt = table.get('vtables', {}).get(cls)         # for a class whose constructor is inlined
        if vt is None:
            vt, = [va for va, name in constructed(str(pe.path)).items() if name == cls]
    else:
        vt = 0x400000 + _publics(str(Path(ctx['pdb']).with_suffix('.map')))[f'??_7{cls}@@6B@']
    fn = struct.unpack_from('<I', pe.data, pe.foff(vt - 0x400000 + table['slot']))[0]
    code = pe.foff(fn - 0x400000)
    if side == 'ours' and pe.data[code] == 0xE9:       # the linker's jump table
        fn += 5 + struct.unpack_from('<i', pe.data, code + 1)[0]
    if side == 'orig' and fn != table['exe']:
        raise ValueError(f'{cls}+{table["slot"]:#x} of the original is {fn:#x}, not {table["exe"]:#x}')
    return fn


def settle(table, inp, pe, addrs, ctx, watch=None):
    fix = dict(inp['fix'] if 'fix' in inp else _NOW.get('fix', {}).get(table['exe'], {}))
    dic = immediates(str(pe.path), table['exe'], table['size'])
    for _ in range(60):
        shared = Shared(inp, dic)
        shared.fix = fix
        m, w = assemble(table, 'orig', dict(inp, trace=1), pe, addrs, ctx, shared, trace=True)
        if watch:
            w.trace = watch(w, shared)
        m.start()
        if not m.error or getattr(w, 'bad', None) is None:
            break
        hit = blame(w)
        if hit is None or hit in fix:
            break
        fix[hit] = 'void*'
    if 'fix' not in inp:                       # a set that brings its own does not depend on the sets before it
        _NOW.setdefault('fix', {})[table['exe']] = fix
    _NOW['last'] = (m, w)
    out = Shared(inp, dic)
    out.fix = fix
    return out


def blame(w):
    """The dword of an object, read lately, that the bad address was made of."""
    for addr, size in reversed(w.reads[-400:]):
        if size != 4:
            continue
        v = struct.unpack('<I', w.m.uc.mem_read(addr, 4))[0]
        if v and -0x10 <= w.bad - v < 0x10000:
            k = (addr - OBJ_LO) // OBJ_STEP
            label, typ, base = w.sh.object(k)
            off = addr - base
            for o, n, _t, path in leaves_of(typ) if typ in headers() else ():
                if o <= off < o + n:
                    return f'{label}.{path}' + (f'.{(off - o) & ~3:#x}' if n > 4 else '')
            return f'{label}.{off:#x}'
    return None


def assemble(table, side, inp, pe, addrs, ctx, shared, trace=False):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = ctx['pdb']
    map_path = str(Path(pdb).with_suffix('.map'))
    ours_pe = _NOW.setdefault(('pe', pdb), None)
    if ours_pe is None:
        from machine import PeImage
        ours_pe = _NOW[('pe', pdb)] = PeImage(Path(pdb).with_suffix('.exe'))
    import run
    exe_path = str(_NOW.get('exe_path') or (pe.path if side == 'orig' else run.DEFAULT_ORIG))
    if side == 'orig':
        _NOW['exe_path'] = exe_path
    table = dict(table, map=map_path, pe_ours=ours_pe)
    shared.ranges = tuple((table.get('range') or {}).items())
    sig = signatures(exe_path, map_path).get(table['exe']) or signatures(exe_path, map_path, True)[table['exe']]
    ret_size = World.sret(sig.ret)
    dwords = sum(stack_dwords(p) for p in sig.params) + (ret_size is not None)
    args = [(f'a{i}', blk_alloc(4), 4, 'val') for i in range(dwords)]
    dummy = blk_alloc(16)
    m = Machine(side, pe, addrs[side], table['convention'], dummy, 16, args)
    w = World(m, table, side, pe, pdb, map_path, exe_path, shared)
    if trace:
        import unicorn
        if not shared.inp.get('trace'):
            m.uc.hook_add(unicorn.UC_HOOK_MEM_READ, w.on_read, begin=OBJ_LO,
                          end=OBJ_LO + OBJ_STEP * OBJ_MAX)
    chitin = shared.place('chitin', 'CBaldurChitin')
    shared.fix.setdefault('chitin.m_pObjectGame', 'CInfGame*')
    game = shared.place('chitin.m_pObjectGame', 'CInfGame')
    assert game
    for key in ('chitin_', 'base_'):
        m.uc.mem_write(addrs[key + side], struct.pack('<I', chitin))
    for a_exe, a_ours, plants in table.get('image_init') or ():
        # runtime-initialized globals: the emu loads file bytes and never runs
        # the CRT dynamic initializers, so (exe address, ours mangled name,
        # [(offset, 'hex bytes'), ...]) plants the true startup values;
        # _publics is an rva (parse_map subtracts the load address), the
        # warp write below adds 0x400000 back for the same reason
        at = a_exe if side == 'orig' else 0x400000 + _publics(map_path)[a_ours]
        for off, data in plants:
            m.uc.mem_write(at + off, bytes.fromhex(data))
    for key, value in shared.inp.get('set', {}).items():       # 'static CChitin::byte_8FB950': 1
        if key.startswith('static '):
            (at, size), = {(at, size) for at, (name, size) in data_labels(map_path)[side == 'ours'].items()
                           if name == key[7:]}
            if isinstance(value, str):         # '&label:type'
                value = shared.place(*value[1:].split(':', 1))
            m.uc.mem_write(at, struct.pack('<I', value & 0xFFFFFFFF)[:size])
    warp = _publics(map_path).get('?pChitin@CWarp@@2PAVCChitin@@A') if side == 'ours' else 0x506908
    if warp:                                   # CWarp::pChitin, 0x906908
        m.uc.mem_write(0x400000 + warp, struct.pack('<I', chitin))
    if table['object']:
        # 'self' names another object as the receiver: the game that chitin leads to
        m.this_addr = shared.place(table.get('self') or 'this', table['object'])
        m.this_size, m.this_init = 0, b''
    vals = []
    if ret_size is not None:
        cell = shared.place('result', '')
        w.touch(cell)
        vals.append(cell)
    other = set()                              # cells that differ because the declarations do
    for i, p in enumerate(sig.params):
        if (sig.name, i) in EXE_PARAMS:
            other.add(len(vals))
            p = EXE_PARAMS[sig.name, i] if side == 'orig' else p
        if stack_dwords(p) == 1:
            w.arg_names[len(vals)] = f'arg{i}', re.sub(r'\bconst\b', '', p).strip()
        vals += w.argument(f'arg{i}', p)
    for (name, _a, _s, _m), v in zip(args, vals):
        m.set_arg(name, 0, struct.pack('<I', v & 0xFFFFFFFF))
        m.block_init[name] = struct.pack('<I', 0 if int(name[1:]) in other else v & 0xFFFFFFFF)
    if sig.ret and sig.ret != 'void' and ret_size is None:
        def result():
            v, ret = m.ret, table.get('ret') or sig.ret
            if ret == 'truth':
                return ['returns', bool(v)]
            v &= 0xFF if ret in BYTES1 else 0xFFFF if ret in BYTES2 else 0xFFFFFFFF
            return ['returns', [f'{v:#x}' if ret == 'COLORREF' else w.name(v)]]
        m.at_end.append(result)
    return m, w


def _argument(self, key, p):
    base = re.sub(r'\bconst\b', '', p).strip()
    n = stack_dwords(base)
    if n == 1:
        v = self.value(key, base, 4)
        if key in (self.case.get('wide') or ()):       # the original's parameter is a dword
            return [v & 0xFF if base in BYTES1 else v & 0xFFFF]
        if self.case.get('clean'):             # the original's callers clear the upper bytes
            v &= 0xFF if base in BYTES1 else 0xFFFF if base in BYTES2 else 0xFFFFFFFF
        elif base in BYTES1:
            v = 0xCCCCCC00 | (v & 0xFF)
        elif base in BYTES2:
            v = 0xCCCC0000 | (v & 0xFFFF)
        return [v]
    if base == 'CResRef':
        return list(struct.unpack('<2I', self.sh.text(key).ljust(8, b'\0')[:8]))
    if base in headers() and base not in POD:
        data, _maps = self.content(key, base)
        data = data.ljust(4 * n, b'\0')
        return list(struct.unpack('<%dI' % n, data[:4 * n]))
    return [self.sh.number(f'{key}.{4 * i}') for i in range(n)]


World.argument = _argument


# ------------------------------------------------------------- the set search

def search(argv):
    import argparse
    import contextlib
    import io
    import random

    import machine
    import run
    import truth
    ap = argparse.ArgumentParser()
    ap.add_argument('addrs', nargs='+')
    ap.add_argument('--ours', type=Path, default=None)
    ap.add_argument('--seeds', type=int, default=40)
    ap.add_argument('--rounds', type=int, default=150)
    ap.add_argument('--show', type=int, default=2, help='differing sets printed in full')
    ap.add_argument('--sizes', type=Path, help='tsv with address, name, file, size')
    ap.add_argument('--real', default='')
    ap.add_argument('--set', default='{}')
    ap.add_argument('--dom', default='{}', help='{key: values} the search keeps to')
    ap.add_argument('--emit', type=Path, nargs='?', const=HERE / 'cases',
                    help='write the case file of a function that differs nowhere')
    ap.add_argument('--allow', default='')
    ap.add_argument('--note', default='')
    ap.add_argument('--skip', default='')
    ap.add_argument('--structs', action='store_true', help='plant the members of STRUCT_OUTS types')
    ap.add_argument('--low', default='', help='callee:n for a parameter the original reads as a word')
    ap.add_argument('--pure', default='', help='callees that answer the same question alike and are not recorded')
    ap.add_argument('--deref', default='', help='callee:n for a parameter the original takes by reference and ours by value')
    ap.add_argument('--pointed', default='', help="callee:n for a reference parameter whose object's bytes are compared too (CASE['pointed'])")
    ap.add_argument('--mute', default='', help='addresses of the original left out: messages to other players')
    ap.add_argument('--wide', default='', help='argN of a BYTE that the original reads as a dword')
    ap.add_argument('--ret')
    ap.add_argument('--self', help='the receiver is this object, e.g. chitin.m_pObjectGame')
    ap.add_argument('--plain', action='store_true', help='changed bytes are numbers, never named as pointers')
    ap.add_argument('--plain-of', default='', help='the same for the objects of these labels only')
    ap.add_argument('--clean', action='store_true', help='BYTE and SHORT values come zero-extended')
    ap.add_argument('--json', type=Path)
    ap.add_argument('--range', help='{pattern of keys: values} drawn and tried for them, kept in the case')
    ap.add_argument('--steer', type=int, default=0, help='then this many inputs aimed at the branches never turned (steer.py)')
    ap.add_argument('--start', help='a python file whose SETS the search starts from (the case itself: "case")')
    ap.add_argument('--one', help='run this one set and print its calls')
    args = ap.parse_args(argv)
    ours = args.ours or run.default_ours()
    pe_o, pe_u = machine.PeImage(run.DEFAULT_ORIG), machine.PeImage(ours / 'iwd2r.exe')
    pdb, map_path = str(ours / 'iwd2r.pdb'), str(ours / 'iwd2r.map')
    publics = truth.parse_map((ours / 'iwd2r.map').read_text(errors='replace'))
    sizes = {}
    for line in args.sizes.read_text().split('\n') if args.sizes else ():
        f = line.split('\t')
        if len(f) > 3:
            sizes[int(f[0], 16)] = int(f[3])
    sigs = signatures(str(run.DEFAULT_ORIG), map_path)
    cases = {a: p for a, _n, p in run.discover(HERE / 'cases')}
    report, set_of_args = {}, eval(args.set)
    for text in args.addrs:
        va = int(text, 16)
        sig = sigs[va] if va in sigs else signatures(str(run.DEFAULT_ORIG), map_path, True)[va]
        table = run.load_case(cases[va].stem, cases[va]).CASE if va in cases else None
        if not {'chitin_ours', 'base_ours'} <= set((table or {}).get('extra') or ()):     # none, or one written by hand
            table = case(va, sizes[va], sig.cls if sig.thiscall else None, sig.name)
        if args.real:
            table['real'] = tuple(table.get('real') or ()) + tuple(args.real.split(','))
        if args.low:
            table['low'] = tuple(args.low.split(','))
        if args.structs:
            table['structs'] = True
        if args.pure:
            table['pure'] = tuple(args.pure.split(','))
        if args.deref:
            table['deref'] = tuple(args.deref.split(','))
        if args.pointed:
            table['pointed'] = tuple(args.pointed.split(','))
        if args.mute:
            table['mute'] = tuple(int(x, 16) for x in args.mute.split(','))
        if args.ret:
            table['ret'] = args.ret
        if args.wide:
            table['wide'] = tuple(args.wide.split(','))
        if args.self:
            table['self'] = args.self
        if args.clean:
            table['clean'] = True
        if args.range:
            table['range'] = {**(table.get('range') or {}), **eval(args.range)}
        if args.plain or args.plain_of:
            table['plain'] = args.plain or tuple(args.plain_of.split(','))
        if args.skip:
            table['skip'] = tuple(table.get('skip') or ()) + tuple(args.skip.split(','))
        if sig.ours is None:
            print(f'{va:#x} {sig.name}: not found once in our map')
            report[text] = {'name': sig.name, 'status': 'nomap'}
            continue
        addrs = {'orig': va, 'ours': sig.ours, 'chitin_orig': 0x8CF6DC, 'base_orig': 0x8CF6D8}
        for k in ('chitin_ours', 'base_ours'):
            addrs[k] = run.resolve(table['extra'][k], machine, truth, publics, pe_u)
        ctx = {'pdb': pdb}
        if args.one:
            inp = eval(args.one)
            shared = settle(table, inp, pe_o, addrs, ctx)
            for side, pe in (('orig', pe_o), ('ours', pe_u)):
                m, w = assemble(table, side, inp, pe, addrs, ctx, shared)
                cover = set()
                if side == 'orig':      # which basic blocks of the original this one input reaches
                    import unicorn
                    m.uc.hook_add(unicorn.UC_HOOK_BLOCK,
                                  lambda _u, a, _s, _d: cover.add(a), begin=va, end=va + table['size'])
                m.start()
                print(side, m.error, 'bad', hex(getattr(w, 'bad', 0)), 'fix', shared.fix if side == 'orig' else '')
                for c in m.calls + [m.terminated]:
                    print('   ', c[:2] if c else '')
                print('    globals', [(hex(a), n, hex(v)) for a, n, v in w.globals][:10])
                if side == 'orig':
                    blocks = leaders(str(run.DEFAULT_ORIG), va, table['size'])
                    print('    blocks', len(blocks & cover), '/', len(blocks),
                          'missed', ' '.join('%x' % x for x in sorted(blocks - cover)))
            continue
        seen, keep, tally, shown, plain, nameless = set(), [], {}, 0, [], set()
        fixed, dom = dict(set_of_args), eval(args.dom)
        rng = random.Random(va)
        dic = immediates(str(run.DEFAULT_ORIG), va, table['size']) or (0, 1)
        corpus = [{'seed': s, 'set': dict(fixed)} for s in range(args.seeds)]
        if args.start:
            path = cases[va] if args.start == 'case' else Path(args.start)
            old = list(run.load_case('start', path).SETS.values())
            for key, v in old[0].get('set', {}).items():       # what every set of the case fixes stays fixed
                if key not in dom and all(i.get('set', {}).get(key, '') == v for i in old):
                    fixed.setdefault(key, v)
            corpus = [{'seed': i.get('seed', 0), 'set': {**i.get('set', {}), **fixed},
                       **({'fix': i['fix']} if 'fix' in i else {})} for i in old] + \
                [{'seed': c['seed'], 'set': dict(fixed)} for c in corpus]
        tried, guide, kinds = 0, None, {}
        if args.steer:
            import steer
            _md, code = exe_code(str(run.DEFAULT_ORIG))
            blocks, succ = leaders(str(run.DEFAULT_ORIG), va, table['size']), successors(str(run.DEFAULT_ORIG), va, table['size'])
            guide = steer.Steer(table.get('range') or {}, blocks, succ, fixed, dom, dic, rng, lambda key: not World.NEVER_NULL.search(key))

            def watch(w, sh):
                return steer.Trace(w, va, table['size'], code, sh)
        while corpus and tried < args.seeds + args.rounds or guide and tried < args.seeds + args.rounds + args.steer:
            inp = corpus.pop(0) if tried < args.seeds + args.rounds and corpus else guide.propose(seen) or \
                {'seed': rng.randrange(1000), 'set': dict(fixed)}
            for key, values in dom.items():
                if inp['set'].get(key) not in values:
                    inp['set'][key] = rng.choice(values)
            tried += 1
            cover = set()
            try:
                shared = settle(table, inp, pe_o, addrs, ctx, watch if guide else None)
                probe, world = _NOW['last']
                m, w = assemble(table, 'orig', inp, pe_o, addrs, ctx, shared)
                import unicorn
                m.uc.hook_add(unicorn.UC_HOOK_BLOCK,
                              lambda _u, a, _s, _d: cover.add(a), begin=va, end=va + table['size'])
                buf = io.StringIO()

                def b(side, _i, pe, _m=m, _sh=shared):
                    return _m if side == 'orig' else assemble(table, side, inp, pe, addrs, ctx, _sh)[0]
                with contextlib.redirect_stdout(buf):
                    verdict = machine.run_case('s', b, inp, pe_o, pe_u, returns='void')
                nameless |= w.nameless
                if m.terminated:
                    verdict += '(assert)'
                if m.error and verdict == 'ERROR':
                    verdict = 'NULL'             # the original itself faults: no contract
                if (m.error or probe.error) and getattr(w, 'bad', None) is not None and not 0x10000 <= w.bad < 0xFFFFFF00:
                    verdict = 'NULL'             # the original itself faults: no contract
            except Exception as e:
                verdict, buf = 'ERROR', io.StringIO(f'\n{type(e).__name__}: {e}')
                if os.environ.get('WORLD_TRACE'):
                    raise
            tally[verdict] = tally.get(verdict, 0) + 1
            new = cover - seen
            if guide and verdict not in ('ERROR', 'NULL'):
                guide.learn(inp, world.trace)
            if verdict in ('EQUAL', 'EQUAL(state)') and len(plain) < 40:
                plain.append((dict(inp, fix=dict(shared.fix)), len(m.calls)))
            if new and verdict not in ('ERROR', 'NULL'):
                seen |= cover
                keep.append((dict(inp, fix=dict(shared.fix)), verdict, cover))
                labels = read_labels(world)
                for _ in range(max(6, args.rounds // 12)):
                    if not labels:
                        break
                    s = dict(inp['set'])
                    for key, t in rng.sample(labels, min(len(labels), rng.choice((1, 1, 2, 3)))):
                        s[key] = mutate(rng, t, dic)
                    corpus.append({'seed': inp['seed'], 'set': s})
            elif keep and len(corpus) == 0 and tried < args.seeds + args.rounds:
                base = rng.choice(keep)[0]
                corpus.append({'seed': rng.randrange(1000), 'set': {
                    k: v for k, v in base['set'].items() if k not in dom or rng.random() < 0.5}})
            if verdict not in ('EQUAL', 'EQUAL(state)', 'EQUAL(assert)', 'NULL') and guide:
                kind = steer.kind_of(buf.getvalue())
                kinds[kind] = kinds.get(kind, 0) + 1
            if verdict not in ('EQUAL', 'EQUAL(state)', 'EQUAL(assert)', 'NULL') and (kinds[kind] == 1 if guide else True) \
                    and shown < args.show:
                shown += 1
                print(f'  {verdict} {inp}')
                for line in buf.getvalue().split('\n')[1:18]:
                    if ('icount' not in line or 'ERROR' in line) and 'ret:' not in line:
                        print('   ', line[:420])
        blocks = leaders(str(run.DEFAULT_ORIG), va, table['size'])
        dead = {b for b in blocks - seen if guide and code(b - 5, 5)[:1] == b'\xe8'
                and b + struct.unpack('<i', code(b - 4, 4))[0] == 0x780C00}     # behind an assertion, which does not return
        miss = sorted(blocks - seen - dead)
        print(f'{va:#x} {sig.name} size={table["size"]}: {tally} blocks {len(blocks & seen)}/{len(blocks)}'
              f' missed {" ".join("%x" % x for x in miss[:14])}'
              + (f' ({len(miss)}, and {len(dead)} behind assertions)' if guide else ''))
        if guide:
            for kind, n in sorted(kinds.items(), key=lambda x: -x[1])[:12]:
                print(f'    {n} x {kind}')
            guide.report(seen)
        if nameless:
            print('    writes data without a label:', ' '.join('%x' % a for a in sorted(nameless)[:12]))
        report[text] = {'name': sig.name, 'tally': tally, 'blocks': [len(blocks & seen), len(blocks)],
                        'sets': [k for k, v, _c in keep if v.startswith('EQUAL')]}
        if args.emit and set(tally) <= {'EQUAL', 'EQUAL(state)', 'EQUAL(assert)', 'NULL'} | set(args.allow.split(',')):
            def cover_of(inp):
                cover = set()
                try:
                    shared = settle(table, inp, pe_o, addrs, ctx)
                except AssertionError:    # a set with one value less may not settle: it covers nothing
                    return cover
                m, _w = assemble(table, 'orig', inp, pe_o, addrs, ctx, shared)
                m.uc.hook_add(unicorn.UC_HOOK_BLOCK, lambda _u, a, _s, _d: cover.add(a),
                              begin=va, end=va + table['size'])
                m.start()
                return cover

            def same(inp):                     # a trimmed set must still agree
                try:
                    shared = settle(table, inp, pe_o, addrs, ctx)
                    with contextlib.redirect_stdout(io.StringIO()):
                        return machine.run_case('s', lambda side, _i, pe: assemble(
                            table, side, inp, pe, addrs, ctx, shared)[0], inp, pe_o, pe_u, returns='void').startswith('EQUAL')
                except AssertionError:
                    return False
            cover_of.same = same
            args.set = repr(fixed)
            write_case(dict(table, map=map_path), args, keep, plain, blocks, seen, cover_of)
    if args.json:
        args.json.write_text(repr(report))


def write_case(table, args, keep, plain, blocks, seen, cover_of):
    """tools/emu/cases/cXXXXXX.py: the fewest of the found sets that together
    reach what all of them reached, and the two busiest plain draws."""
    pool = [(i, c & blocks) for i, v, c in keep if v in ('EQUAL', 'EQUAL(state)', 'EQUAL(assert)')]
    want, got, picked = set().union(*(c for _i, c in pool)) if pool else set(), set(), []
    while got != want:
        inp, cover = max(pool, key=lambda p: (len(p[1] - got), -len(p[0]['set'])))
        got |= cover
        picked.append((inp, cover))
    sets = []
    for inp, cover in picked:
        bare = dict(inp, fix={})               # most find the nameless pointers again by themselves
        if inp['fix'] and cover <= cover_of(bare) and cover_of.same(bare):
            inp = bare
        keys = [k for k in inp['set'] if k not in eval(args.dom) and k not in eval(args.set)]
        size = max(1, len(keys) // 2)
        while keys:                            # what it does not need: half of the values at once, then a quarter, then one by one
            at = 0
            while at < len(keys):
                less = dict(inp, set={k: v for k, v in inp['set'].items() if k not in keys[at:at + size]})
                if cover <= cover_of(less) and cover_of.same(less):
                    inp = less
                    del keys[at:at + size]
                else:
                    at += size
            if size == 1:
                break
            size //= 2
        sets.append(inp)
    for inp, _n in sorted(plain, key=lambda p: -p[1]):
        if len(sets) >= len(picked) + 2:
            break
        if inp not in sets:
            sets.append(inp)
    got = set().union(*(cover_of(inp) & blocks for inp in sets)) if sets else set()
    if not any(inp['fix'] for inp in sets):
        sets = [{k: v for k, v in inp.items() if k != 'fix'} for inp in sets] if not _NOW.get('fix', {}).get(table['exe']) else sets
    va = table['exe']
    out = [f'"""0x{va:X} {table["name"]}, in a made-up world (tools/emu/world.py).', '',
           f'{len(sets)} sets, found by the search in that module; they reach {len(got)} of the {len(blocks)}',
           'basic blocks of the original.' + (' ' + args.note if args.note else ''), '"""', 'import world', '']
    if table.get('real'):
        table['real'] = tuple(dict.fromkeys(table['real']))
    if table.get('range'):                     # only the bounds that bound something here
        table['range'] = {k: v for k, v in table['range'].items() if k in _NOW.get('ranged', ())}
    more = ''.join(f', {k}={table[k]!r}' for k in ('real', 'skip', 'pure', 'low', 'deref', 'mute', 'slots', 'stub', 'ret', 'wide', 'self', 'clean', 'plain', 'range', 'structs', 'pointed', 'no_fill', 'add_stubs') if table.get(k))
    if len(our_functions(table['map']).get(table['name'], ())) > 1:      # an overload: by its mangled name
        at = signatures(str(_NOW['exe_path']), table['map'])[va].ours
        more = f", ours=('map', {next(k for k, v in _publics(table['map']).items() if v + 0x400000 == at)!r})" + more
    out += [f'CASE = world.case(0x{va:X}, {table["size"]}, {table["object"]!r}, {table["name"]!r}{more})', '', 'SETS = {']
    for i, inp in enumerate(sets):
        body = f"{{'seed': {inp['seed']}"
        if inp['set']:
            body += ", 'set': {" + ', '.join(f'{k!r}: {v!r}' for k, v in inp['set'].items()) + '}'
        if 'fix' in inp:
            body += f", 'fix': {inp['fix']!r}"
        line = f"    'draw-{i}': {body}}},"
        if len(line) > 110 and inp['set']:
            line = f"    'draw-{i}': {{'seed': {inp['seed']}, 'set': {{\n" + \
                ''.join(f'        {k!r}: {v!r},\n' for k, v in inp['set'].items()) + \
                ('    }}' if 'fix' not in inp else f"    }}, 'fix': {inp['fix']!r}}}") + ','
        out.append(line)
    out += ['}', '', '', 'def build(side, inp, pe, addrs, ctx):',
            '    return world.build(CASE, side, inp, pe, addrs, ctx)', '']
    (args.emit / f'c{va:x}.py').write_text('\n'.join(out))
    print(f'    wrote c{va:x}.py: {len(sets)} sets, {len(got)}/{len(blocks)} blocks')


def read_labels(w):
    out = {}
    for addr, _size in w.reads:
        k = (addr - OBJ_LO) // OBJ_STEP
        if not w.sh.object(k):
            continue
        label, typ, base = w.sh.object(k)
        off = addr - base
        if typ in headers():
            for o, n, t, path in leaves_of(typ):
                if o <= off < o + n:
                    if LISTS.match(t):
                        out[f'{label}.{path}.count'] = 'count'
                    elif VECTOR.match(t):
                        out[f'{label}.{path}.count'] = 'count'
                    elif n <= 4 and not t.endswith('*') and not re.search(r'(Share|Deny)#\d+\.out2$', label + path[4:]):
                        out[f'{label}.{path}'] = 'row' if ROW.search(path) else \
                            'travel' if path == 'field_142' else t
                    elif t.endswith('*') and not World.NEVER_NULL.search(f'{label}.{path}'):
                        out[f'{label}.{path}'] = 'null'
                    break
        elif not typ.startswith('node:'):
            out[f'{label}.{off:#x}'] = typ
    out.update(w.asked)
    rets = {sig.name: sig.ret for sig in w.sigs.values()}
    for name, n in w.count.items():
        if name in ('iat', 'new', 'heap'):
            continue
        short = name.split('::')[-1] if '->' not in name else name
        for k in range(n):
            out[f'{short}#{k}.ret'] = 'BOOL' if rets.get(name) in ('BOOL', 'BOOLEAN') or \
                re.match(r'(.*->)?(Is|Can|Has)[A-Z]', short) else 'any'
    sig = w.sigs[w.case['exe']]
    for i, p in enumerate(sig.params):
        if stack_dwords(p) == 1 and not p.endswith(('*', '&')) and p != 'CString':
            out[f'arg{i}'] = p
    return sorted(out.items())


ROW = re.compile(r'\b(m_nTop\w+|field_1852)$')            # the first row a list shows: never below 0


def mutate(rng, t, dic):
    if t == 'travel':
        return 1 + rng.randrange(12)
    if t == 'row':
        return rng.randrange(20)
    if t == 'count':
        return rng.randrange(4)
    if t == 'null':
        return rng.choice((0, None))
    if t in ('BOOL', 'BOOLEAN'):
        return rng.randrange(2)
    return rng.choice((0, 1, 2, 3, rng.randrange(12), rng.choice(dic), rng.choice(dic), rng.choice(dic)))


@memo
def leaders(path, va, size):
    """Basic-block starts reachable by direct flow (jump tables followed)."""
    md, read = exe_code(path)
    todo, seen, blocks = [va], set(), set()
    end = va + size
    while todo:
        at = todo.pop()
        if at in blocks or not va <= at < end:
            continue
        blocks.add(at)
        for ins in md.disasm(read(at, end - at), at):
            if ins.address in seen:
                break
            seen.add(ins.address)
            mn = ins.mnemonic
            if mn == 'ret':
                break
            if mn == 'jmp' and not ins.op_str.startswith('0x'):
                m = re.search(r'\*4 \+ (0x[0-9a-f]+)\]', ins.op_str)
                if m:
                    t = int(m[1], 16)
                    while True:
                        v = struct.unpack('<I', read(t, 4))[0]
                        if not va <= v < end:
                            break
                        todo.append(v)
                        t += 4
                break
            if mn.startswith('j'):
                todo.append(int(ins.op_str, 16))
                if mn == 'jmp':
                    break
                todo.append(ins.address + ins.size)
                break
            if mn == 'call':
                todo.append(ins.address + ins.size)
                break
    return blocks


@memo
def successors(path, va, size):
    """{address of a conditional or table jump: where it may go}."""
    md, read = exe_code(path)
    out = {}
    for at in leaders(path, va, size):
        for ins in md.disasm(read(at, va + size - at), at):
            mn = ins.mnemonic
            if mn == 'jmp' and not ins.op_str.startswith('0x'):
                m = re.search(r'\*4 \+ (0x[0-9a-f]+)\]', ins.op_str)
                t = int(m[1], 16) if m else 0
                while t:
                    v = struct.unpack('<I', read(t, 4))[0]
                    if not va <= v < va + size:
                        break
                    out.setdefault(ins.address, []).append(v)
                    t += 4
            elif mn[0] == 'j' and mn != 'jmp':
                out[ins.address] = [int(ins.op_str, 16), ins.address + ins.size]
            if mn == 'ret' or mn[0] == 'j':
                break
    return out


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent))
    import world                      # the module the cases import, not __main__
    sys.exit(world.search(sys.argv[1:]))
