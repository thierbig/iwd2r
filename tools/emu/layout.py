#!/usr/bin/env python3
"""Class-layout reconciliation between the original VC6 exe and our MSVC build.

The headers carry the original exe's member offsets as `/* XXXX */` comments
on every data member (base-class members are base-relative, derived members
absolute).  Our build's PDB carries the same layout, at MSVC's natural
alignment instead of VC6's pack(2).  field_map() joins the two into
{exe_offset: our_offset} so the differential emulator can compare `this`
writes across the layout drift; members that exist on only one side are
reported, never guessed.

  exe_offsets(header_text, cls)          -> {member: exe_offset}
  our_offsets(pdb_path, cls)             -> {member: (our_offset, size)}
  field_map(cls, header_dir, pdb_path)   -> FieldMap(map, exe_only, ours_only)

The llvm-pdbutil-18 `dump -types` parse is cached (parsed, not raw) under
$XDG_CACHE_HOME/iwd2r/emu/ (default ~/.cache/iwd2r/emu/), keyed by pdb
size+mtime.  This module needs no third-party packages.
"""

import json
import os
import re
import subprocess
import sys
from collections import namedtuple
from pathlib import Path

PDBUTIL = 'llvm-pdbutil-18'

# bump when the parsed-table shape changes (e.g. synthetic basic records)
# or the parse changes what it stores (v3: duplicate class records now
# collapse to the highest index, not the first); caches with a different
# version are treated as absent
CACHE_VERSION = 3

# --------------------------------------------------------------- type sizes

# VC6/Win32 scalar and MFC types appearing as data members in src/*.h.
HEADER_BUILTIN = {
    'void': 0, 'char': 1, 'signed char': 1, 'unsigned char': 1, 'BYTE': 1, 'CHAR': 1,
    'BOOLEAN': 1, 'bool': 1, 'short': 2, 'SHORT': 2, 'unsigned short': 2,
    'USHORT': 2, 'WORD': 2, 'wchar_t': 2, 'int': 4, 'signed int': 4,
    'unsigned int': 4, 'UINT': 4, 'unsigned': 4, 'long': 4, 'LONG': 4,
    'unsigned long': 4, 'ULONG': 4, 'DWORD': 4, 'BOOL': 4, 'float': 4,
    'HRESULT': 4, 'SCODE': 4, '__int64': 8, 'unsigned __int64': 8,
    'LONG64': 8, 'ULONGLONG': 8, 'LONGLONG': 8, 'double': 8,
    'CPoint': 8, 'CSize': 8, 'CRect': 16, 'CString': 4, 'POSITION': 4,
    'STRREF': 4, 'ULONG32': 4, 'UINT32': 4, 'INT32': 4, 'UINT64': 8,
    'LONG32': 4, 'INT': 4, 'RESID': 4, 'DWORD_PTR': 4, 'UINT_PTR': 4, 'INT_PTR': 4,
    'LONG_PTR': 4, 'HWND': 4, 'RECT': 16, 'SCRIPTNAME': 32,
    'CKeyInfo': 8,
}

# Names as llvm-pdbutil prints basic types inline: `0x0074 (int)`.
PDB_BUILTIN = {
    'void': 0, 'char': 1, 'unsigned char': 1, 'signed char': 1, 'bool': 1,
    'char16_t': 2, 'short': 2, 'unsigned short': 2, 'signed short': 2,
    'wchar_t': 2, 'char32_t': 4, 'int': 4, 'unsigned': 4, 'unsigned int': 4,
    'signed int': 4, 'long': 4, 'unsigned long': 4, 'signed long': 4,
    'float': 4, 'double': 8, 'long double': 8, '__int64': 8,
    'unsigned __int64': 8, 'long long': 8, 'unsigned long long': 8,
    'signed __int64': 8,
}

FieldMap = namedtuple('FieldMap', 'map exe_only ours_only')

# ------------------------------------------------------------ header parsing

_CLASS_RE = re.compile(r'^\s*(?:typedef\s+)?(?:class|struct)\s+([A-Za-z_]\w*)\s*'
                       r'(?::\s*([^{;]+))?\s*\{', re.MULTILINE)
_MEMBER_RE = re.compile(r'/\*\s*(?:0[xX])?([0-9A-Fa-f]{3,8})\s*\*/\s*([^;{}]+);')
# `Type  name`, `Type  name[N]`, `Type  name = init`, `Type* name`
_DECL_RE = re.compile(r'^(?P<type>.+?)\s*\b(?P<name>[A-Za-z_]\w*)\s*'
                      r'(?P<dims>(?:\[[^\]]*\])*)\s*(?:=\s*.+)?$')
_DIM_RE = re.compile(r'\[(\d+)\]')

_ACCESS = {'public', 'private', 'protected', 'virtual'}


def _align2(n):
    return (n + 1) & ~1


def parse_header_classes(text):
    """{class name: {'bases': [name], 'virtual': bool,
                     'members': [(offset, type, name, dims)]}} for one header."""
    out = {}
    for m in _CLASS_RE.finditer(text):
        name, bases_decl = m.group(1), (m.group(2) or '')
        # body = up to the matching close brace (inner braces all balance)
        depth, i = 1, m.end()
        while i < len(text) and depth:
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
            i += 1
        body = text[m.end():i]
        bases = []
        for part in bases_decl.split(','):
            toks = [t for t in part.replace('\n', ' ').split() if t not in _ACCESS]
            if toks:
                bases.append(toks[-1].strip())
        members, has_virtual = [], False
        for mm in _MEMBER_RE.finditer(body):
            off, decl = int(mm.group(1), 16), mm.group(2).strip()
            if 'virtual' in decl.split() or 'override' in decl.split():
                has_virtual = True
                continue                       # vtable slot (has its own comment)
            if '(' in decl or 'static' in decl.split():
                if 'static' not in decl.split():
                    has_virtual = has_virtual or 'virtual' in decl
                continue                       # method / function pointer
            dm = _DECL_RE.match(decl)
            if not dm:
                continue
            dims = _DIM_RE.findall(dm.group('dims') or '')
            members.append((off, dm.group('type').strip(), dm.group('name'), dims))
        if 'virtual' in body or 'override' in body:
            has_virtual = True
        out[name] = {'bases': bases, 'virtual': has_virtual, 'members': members}
    return out


def _exe_sizeof(type_str, dims, resolve, warn, where):
    """Data-member size on the exe side, from the declared type."""
    if dims:
        elem = _exe_sizeof(type_str, [], resolve, warn, where)
        n = 1
        for d in dims:
            n *= int(d)
        return None if elem is None else elem * n
    t = type_str.strip()
    while t.startswith('const '):
        t = t[6:].strip()
    if t.endswith('*') or t.endswith('&'):
        return 4
    if t in HEADER_BUILTIN:
        return HEADER_BUILTIN[t]
    if t.startswith('enum '):
        return 4                            # all our enums are int-sized
    rec = resolve(t)
    if rec is not None:
        return exe_class_size(rec, resolve, warn)
    warn(f'{where}: unknown member type {t!r}')
    return None


def exe_class_size(rec, resolve, warn):
    """exe-side sizeof(rec): align_up(max member end, 2); vfptr counts 4."""
    end = 4 if rec['virtual'] else 0
    ms = sorted(rec['members'])
    for i, (off, t, name, dims) in enumerate(ms):
        nxt = ms[i + 1][0] if i + 1 < len(ms) else None
        size = (nxt - off) if nxt is not None else \
            _exe_sizeof(t, dims, resolve, warn, f'{name}')
        if size is not None:
            end = max(end, off + size)
        for b in rec['bases']:
            brec = resolve(b)
            if brec is not None:
                end = max(end, exe_class_size(brec, resolve, warn))
    return _align2(end)


def _exe_flat(texts, cls, warn, seen=None):
    """[(member, abs_exe_off, exe_size)] for cls, inherited members included.

    Derived-member comments are already absolute; base-member comments are
    base-relative and get shifted by the running base placement (bases are
    laid out in declaration order, each 2-aligned after the previous).
    """
    seen = seen or set()
    if cls in seen:
        warn(f'{cls}: inheritance cycle')
        return []
    seen = seen | {cls}
    rec = texts.get(cls)
    if rec is None:
        warn(f'{cls}: class not found in headers')
        return []

    def resolve(name):
        return texts.get(name)

    out = []
    base_start = 0
    for b in rec['bases']:
        brec = texts.get(b)
        if brec is None:
            # base declared but no header under src/ (MFC CObject, template
            # bases like CResHelper<CResItem, 1005>): treat as size 0.  The
            # base's own member comments are unknown either way, so only the
            # derived members (absolute comments) are affected -- and they
            # are not shifted by base_start to begin with.
            warn(f'{cls}: base {b!r} has no header; assumed empty')
            continue
        for name, off, size in _exe_flat(texts, b, warn, seen):
            out.append((name, base_start + off, size))
        bsz = exe_class_size(brec, resolve, warn)
        base_start = _align2(base_start + bsz)

    ms = sorted(rec['members'])
    for i, (off, t, name, dims) in enumerate(ms):
        nxt = ms[i + 1][0] if i + 1 < len(ms) else None
        size = (nxt - off) if nxt is not None else \
            _exe_sizeof(t, dims, resolve, warn, f'{cls}.{name}')
        out.append((name, off, size))
    return out


def exe_offsets(header_text, cls, headers=None):
    """{member: exe_offset} for cls within header_text.

    headers: optional {class: header_text} index (or callable class->text)
    used to follow base classes declared in other files.  Unknown members
    are reported on stderr, never guessed.
    """
    warn = lambda msg: print(f'exe_offsets: {msg}', file=sys.stderr)

    def texts_for(names):
        d = {}
        for n in names:
            if callable(headers):
                t = headers(n)
            elif isinstance(headers, dict):
                t = headers.get(n)
            else:
                t = None
            if t is not None:
                d.update(parse_header_classes(t))
        return d

    texts = parse_header_classes(header_text)
    if headers is not None:
        # keep pulling headers for unseen base classes until closure
        # (bounded rounds; parse_header_classes is cycle-safe downstream)
        for _ in range(8):
            need = set()
            for rec in texts.values():
                need |= {b for b in rec['bases'] if b not in texts}
            if not need:
                break
            texts.update(texts_for(need))
    return {name: off for name, off, _size in _exe_flat(texts, cls, warn)}


def exe_offsets_dir(cls, header_dir):
    """{member: exe_offset} for cls over every header under header_dir."""
    warn = lambda msg: print(f'exe_offsets_dir: {msg}', file=sys.stderr)
    return {name: off
            for name, off, _s in _exe_flat(header_index(header_dir), cls, warn)}


def exe_members_dir(cls, header_dir):
    """{member: (exe_offset, size)} for cls over every header under header_dir."""
    warn = lambda msg: print(f'exe_offsets_dir: {msg}', file=sys.stderr)
    return {name: (off, size)
            for name, off, size in _exe_flat(header_index(header_dir), cls, warn)}


# --------------------------------------------------------------- PDB parsing

def _cache_path(pdb_path):
    base = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    d = Path(base) / 'iwd2r' / 'emu'
    st = pdb_path.stat()
    return d / f'types-{st.st_size}-{int(st.st_mtime)}.json'


def _basic_size(paren):
    """Size of an inline-printed basic type: `int`, `unsigned`, `void*`, ..."""
    t = paren.strip()
    while 'const' in t.split():
        t = ' '.join(w for w in t.split() if w != 'const')
    if '*' in t or '&' in t:
        return 4                                 # x86 pointers/references
    return PDB_BUILTIN.get(t)


def _parse_pdb_types(text):
    """Parse `llvm-pdbutil dump -types` output.

    Returns {class name: [(offset, size, member)] ...} flattened?  No --
    returns the raw table {'classes': {name: def_index}, 'types': {...}}
    with sizes resolved, compact enough to cache as JSON.
    """
    types = {}          # index(int) -> record dict
    classes = {}        # name -> defining index (non-forward)
    cur = None          # current record index being read
    pending_cont = None

    def new(idx, rec):
        types[idx] = rec
        return rec

    lines = text.splitlines()
    i = 0
    hdr = re.compile(r'^\s+0x([0-9A-Fa-f]+) \| LF_(\w+)(?: \[size = \d+\])?(.*)$')
    while i < len(lines):
        line = lines[i]
        m = hdr.match(line)
        if not m:
            i += 1
            continue
        idx, kind, rest = int(m.group(1), 16), m.group(2), m.group(3)
        i += 1
        if kind in ('CLASS', 'STRUCTURE', 'UNION', 'INTERFACE'):
            nm = re.match(r'\s*`([^`]+)`', rest)
            name = nm.group(1) if nm else ''
            rec = new(idx, {'kind': 'class', 'name': name, 'sizeof': 0,
                            'fieldlist': None})
            while i < len(lines) and lines[i].startswith('        ') \
                    and ' | LF_' not in lines[i]:
                l = lines[i]
                fm = re.search(r'field list: (0x[0-9A-Fa-f]+|<no type>)', l)
                if fm:
                    rec['fieldlist'] = None if fm.group(1) == '<no type>' \
                        else int(fm.group(1), 16)
                sm = re.search(r'sizeof (\d+)', l)
                if sm:
                    rec['sizeof'] = int(sm.group(1))
                i += 1
            if rec['fieldlist'] is not None:
                # The type stream is append-only, so a class whose layout
                # changed across incremental builds carries SEVERAL full
                # records, and the stale ones have the LOWER indices: the
                # linked codegen follows the newest TU's record.  Measured
                # on the CBaldurChitin incident (2026-12-05): five full
                # records, only the highest (0x1C5F5, sizeof 20368) has
                # m_cMessageHandler at 18896 -- exactly the six
                # `lea eax,[ecx+0x49d0]` sites of the linked exe, with zero
                # hits for the first-wins pick's 0x45c4.  Same shape as the
                # CUIControlBase 0x6B8A/0x1C1EC and CInfButtonArray
                # 0x5941/0x1C1EB precedents in _pick_full_record (there,
                # too, the live record is the higher index).  First-wins
                # setdefault therefore picked a systematically DEAD layout
                # and mis-seeded every chitin-anchored emu case; the
                # default pick is the HIGHEST index.
                old = classes.get(name)
                if old is None or idx > old:
                    classes[name] = idx
        elif kind == 'ENUM':
            nm = re.match(r'\s*`([^`]+)`', rest)
            name = nm.group(1) if nm else ''
            rec = new(idx, {'kind': 'enum', 'name': name, 'underlying': 4})
            while i < len(lines) and lines[i].startswith('        ') \
                    and ' | LF_' not in lines[i]:
                um = re.search(r'underlying type: 0x[0-9A-Fa-f]+ \(([^)]+)\)', lines[i])
                if um:
                    rec['underlying'] = PDB_BUILTIN.get(um.group(1).strip(), 4)
                i += 1
        elif kind == 'FIELDLIST':
            rec = new(idx, {'kind': 'fieldlist', 'members': [], 'bclasses': [],
                            'cont': None})
            # entries run until the next record header; unhandled entry kinds
            # (STMEMBER/ONEMETHOD/METHOD and their continuation lines) are
            # skipped line-by-line
            while i < len(lines) and not hdr.match(lines[i]):
                l = lines[i].strip()
                mm = re.match(r'- LF_MEMBER \[name = `([^`]+)`, '
                              r'Type = (0x[0-9A-Fa-f]+)'
                              r'(?: \(([^)]*)\))?, '
                              r'offset = (\d+)', l)
                if mm:
                    ti, paren = int(mm.group(2), 16), mm.group(3)
                    if paren is not None and ti < 0x1000 \
                            and str(ti) not in types:
                        # basic types print inline; low TPI indices are never
                        # record headers, so a synthetic record is safe
                        types[str(ti)] = {'kind': 'basic',
                                          'size': _basic_size(paren)}
                    rec['members'].append((int(mm.group(4)), ti, mm.group(1)))
                    i += 1
                    continue
                if l == '- LF_BCLASS':
                    nx = lines[i + 1].strip() if i + 1 < len(lines) else ''
                    tm = re.match(r'type = 0x([0-9A-Fa-f]+), offset = (\d+)', nx)
                    if tm:
                        rec['bclasses'].append((int(tm.group(2)),
                                                int(tm.group(1), 16)))
                    i += 2                        # entry spans two lines
                    continue
                cm = re.match(r'- LF_INDEX continuation = 0x([0-9A-Fa-f]+)', l)
                if cm:
                    rec['cont'] = int(cm.group(1), 16)
                i += 1
        elif kind == 'POINTER':
            new(idx, {'kind': 'pointer', 'size': 4})       # x86: always ptr32
        elif kind == 'ARRAY':
            while i < len(lines) and ' | LF_' not in lines[i]:
                sm = re.match(r'\s*size: (\d+),', lines[i])
                if sm:
                    new(idx, {'kind': 'array', 'size': int(sm.group(1))})
                    i += 1
                    break
                i += 1
        elif kind == 'MODIFIER':
            rec = new(idx, {'kind': 'modifier', 'referent': None})
            while i < len(lines) and lines[i].startswith('        ') \
                    and ' | LF_' not in lines[i]:
                rm = re.match(r'\s*referent = (0x[0-9A-Fa-f]+)', lines[i])
                if rm:
                    rec['referent'] = int(rm.group(1), 16)
                i += 1
        elif kind == 'TYPEDEF':
            rec = new(idx, {'kind': 'typedef', 'referent': None})
            while i < len(lines) and lines[i].startswith('        ') \
                    and ' | LF_' not in lines[i]:
                rm = re.search(r'type = (0x[0-9A-Fa-f]+)', lines[i])
                if rm:
                    rec['referent'] = int(rm.group(1), 16)
                i += 1
        # other kinds (arglists, procedures, ...) are irrelevant to layout
    return {'classes': classes, 'types': {str(k): v for k, v in types.items()}}


def load_pdb_types(pdb_path, verbose=False):
    """Parsed type table for pdb_path, cached by pdb size+mtime."""
    pdb_path = Path(pdb_path)
    cache = _cache_path(pdb_path)
    if cache.exists():
        try:
            data = json.loads(cache.read_text())
            if data.get('_v') == CACHE_VERSION:
                return data
        except (ValueError, OSError):
            pass
    out = subprocess.run([PDBUTIL, 'dump', '-types', str(pdb_path)],
                         capture_output=True, text=True, check=True)
    table = _parse_pdb_types(out.stdout)
    table['_v'] = CACHE_VERSION
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix('.tmp')
        tmp.write_text(json.dumps(table))
        tmp.replace(cache)
    except OSError as e:
        if verbose:
            print(f'layout: cache write failed: {e}', file=sys.stderr)
    return table


def _tsize(table, ti, warn, seen=None):
    """Size in bytes of PDB type index ti, or None if unresolvable."""
    seen = seen or frozenset()
    if ti in seen:
        return None
    rec = table['types'].get(str(ti))
    if rec is None:
        # basic types appear inline as `0x0074 (int)` and have no record
        return None
    seen = seen | {ti}
    k = rec['kind']
    if k == 'pointer':
        return 4
    if k == 'array':
        return rec['size']
    if k == 'modifier' or k == 'typedef':
        return None if rec.get('referent') is None else \
            _tsize(table, rec['referent'], warn, seen)
    if k == 'enum':
        return rec.get('underlying', 4)
    if k == 'class':
        if rec['sizeof']:
            return rec['sizeof']
        # forward ref: resolve by name to the full definition's record
        full = table['classes'].get(rec.get('name'))
        if full is not None and full != ti:
            frec = table['types'].get(str(full))
            if frec and frec.get('sizeof'):
                return frec['sizeof']
        return None
    if k == 'basic':
        return rec.get('size')
    return None


def _fieldlist_chain(table, ti):
    """All field-list records reachable from ti via LF_INDEX continuations."""
    out, seen = [], set()
    while ti is not None and ti not in seen:
        seen.add(ti)
        rec = table['types'].get(str(ti))
        if not rec or rec.get('kind') != 'fieldlist':
            break
        out.append(rec)
        ti = rec.get('cont')
    return out


def _pick_full_record(table, cls, sizeof, warn):
    """ti for cls's full definition.  With sizeof set, the one full record
    with that sizeof: stale TUs leave DUPLICATE full definitions in the PDB
    (different effective layout per TU), and the record matching the linked
    codegen is not always the first (CUIControlBase 0x6B8A/0x1C1EC,
    CInfButtonArray 0x5941/0x1C1EB).  A dict picks PER CLASS: a with-members
    derivative (CProjectileSingleTarget 712) and its base (CProjectile 436)
    have different linked sizeofs, and the same int would leave one of the
    two on the stale first-wins record."""
    if isinstance(sizeof, dict):
        sizeof = sizeof.get(cls)    # classes absent from the dict: default
    ti = table['classes'].get(cls)
    if ti is None or not sizeof:
        return ti
    rec = table['types'].get(str(ti), {})
    if rec.get('sizeof') == sizeof:
        return ti
    hits = [k for k, r in table['types'].items()
            if r.get('kind') == 'class' and r.get('name') == cls
            and r.get('sizeof') == sizeof]
    if len(hits) == 1:
        return int(hits[0])          # types keys are decimal strings
    warn(f'{cls}: {len(hits)} full PDB records with sizeof {sizeof}; '
         f'keeping the default pick 0x{ti:X}')
    return ti


def _our_flat(table, cls, warn, seen=None, base_off=0, ti=None, sizeof=None):
    """[(member, our_off, size)] for cls, inherited members included.

    sizeof propagates to BASE classes: a derived record's own fieldlist
    is often empty (all members inherited) and its base ti is a forward
    ref, so the base resolves by name -- and without the sizeof filter
    that lands on the stale first-wins record (CProjectile84DAD4
    flattened via CProjectile sizeof 424 instead of the linked 436).
    """
    if seen and cls in seen:
        warn(f'{cls}: inheritance cycle')
        return []
    seen = (seen or frozenset()) | {cls}
    if ti is None:
        ti = _pick_full_record(table, cls, sizeof, warn)
    if ti is None:
        warn(f'{cls}: class not found in PDB')
        return []
    rec = table['types'][str(ti)]
    out = []
    for fl in _fieldlist_chain(table, rec.get('fieldlist')):
        for off, bti in fl['bclasses']:
            brec = table['types'].get(str(bti), {})
            bname = brec.get('name') or f'<type 0x{bti:X}>'
            out += _our_flat(table, bname, warn, seen, base_off + off,
                             sizeof=sizeof)
        for off, mti, name in fl['members']:
            size = _tsize(table, mti, warn)
            if size is None:
                warn(f'{cls}.{name}: unresolved member type 0x{mti:X}')
            out.append((name, base_off + off, size))
    return out


def our_offsets(pdb_path, cls, verbose=False, sizeof=None):
    """{member: (our_offset, size)} for cls from the build's PDB."""
    warn = lambda msg: print(f'our_offsets: {msg}', file=sys.stderr)
    table = load_pdb_types(pdb_path, verbose=verbose)
    ti = _pick_full_record(table, cls, sizeof, warn)
    return {name: (off, size)
            for name, off, size in _our_flat(table, cls, warn, ti=ti,
                                             sizeof=sizeof)}


def nested_offset(pdb_path, cls, path, verbose=False, sizeof=None):
    """Byte offset of a nested member, resolved live through the build PDB:
    path ('m_explosion3', 'm_sound') walks cls -> m_explosion3 -> m_sound,
    each step's offset taken from that step's own record, so cases never
    hard-code ours-side offsets (the layout-move rot: c509730 / c467a80 /
    c536fc0 pattern).  sizeof pins only the TOP-level record; nested steps
    use the default pick (member type records are shared, not stale
    duplicated per TU).  Raises KeyError loudly on a stale path -- a
    silently wrong offset would fake an EQUAL."""
    warn = lambda msg: print(f'nested_offset: {msg}', file=sys.stderr)
    table = load_pdb_types(pdb_path, verbose=verbose)
    ti = _pick_full_record(table, cls, sizeof, warn)
    flat = {name: off for name, off, _size
            in _our_flat(table, cls, warn, ti=ti, sizeof=sizeof)}
    off = flat[path[0]]            # KeyError = stale path, loud
    mti = _member_ti(table, ti, path[0])
    for name in path[1:]:
        cti = _class_ti(table, mti)
        if cti is None:
            raise KeyError(f'{cls}.' + '.'.join(path)
                           + f': {path[0]} is not a class-typed member')
        sub = {n: o for n, o, _s in _our_flat(table, cls, warn, ti=cti)}
        off += sub[name]           # KeyError = stale path, loud
        mti = _member_ti(table, cti, name)
    return off


# ------------------------------------------------------- PDB data symbols

_SYM_LDATA = re.compile(r'^\s*\d+ \| S_LDATA32 \[size = \d+\] `([^`]+)`\s*$')
_SYM_ADDR = re.compile(r'addr = (\d{4}):(\d+)')
_SYM_MOD = re.compile(r'^Mod (\d+) \| `(.+)`:\s*$')


def load_pdb_data_symbols(pdb_path, verbose=False):
    """{(obj stem, name): (section (1-based), byte offset in section)} for
    every S_LDATA32 storage record in the build PDB -- file-scope statics
    live here and nowhere else: they are absent from the link map (only
    publics are listed) and from -types.  llvm-pdbutil-18 prints the address
    DECIMAL (s_nPanelX's `addr = 0003:5544` is 0x15A8 into section 3, i.e.
    VA 0xEA55A8 when section 3 sits at 0xEA4000 -- verified against the
    compiled code of CSwitchCDStatus::Init twice); parse base 10, never 16.
    Records are keyed by the owning module's obj stem because a file-scope
    static is TU-LOCAL: several TUs may each carry their own same-named
    static at different storages (nameMangler exists in two), so a bare
    name is ambiguous and the caller disambiguates via our_data_symbols'
    module hint.  Duplicate records with identical storage (the linker
    keeps both TU's records when the linker folded the sections) collapse.
    Records without an `addr =` continuation (register-allocated locals)
    and S_FILESTATIC enreg dummies are skipped: only real storage
    addresses count.  Cached by pdb size+mtime like load_pdb_types (the
    full dump is ~8s and every case build() would otherwise pay it)."""
    pdb_path = Path(pdb_path)
    st = pdb_path.stat()
    base = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    cache = Path(base) / 'iwd2r' / 'emu' / \
        f'data-{st.st_size}-{int(st.st_mtime)}.json'
    if cache.exists():
        try:
            data = json.loads(cache.read_text())
            if data.get('_v') == CACHE_VERSION:
                return {(m, n): (s, o) for m, n, s, o in data['items']}
        except (ValueError, OSError, TypeError):
            pass
    out = subprocess.run([PDBUTIL, 'dump', '-symbols', str(pdb_path)],
                         capture_output=True, text=True, check=True)
    syms = {}
    mod = None
    lines = out.stdout.splitlines()
    for i, line in enumerate(lines):
        mm = _SYM_MOD.match(line)
        if mm:
            # llvm-pdbutil prints the obj's full Windows path; POSIX Path
            # treats backslashes as name characters, so normalize first or
            # the "stem" is the whole path string.
            mod = Path(mm.group(2).replace('\\', '/')).stem
            continue
        m = _SYM_LDATA.match(line)
        if not m or mod is None or i + 1 >= len(lines):
            continue
        cont = lines[i + 1]
        am = _SYM_ADDR.search(cont)
        if not am:                       # register/local record: no storage
            continue
        sec, off = int(am.group(1), 10), int(am.group(2), 10)
        syms[(mod, m.group(1))] = (sec, off)
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix('.tmp')
        tmp.write_text(json.dumps(
            {'_v': CACHE_VERSION,
             'items': [[m, n, s, o] for (m, n), (s, o) in syms.items()]}))
        tmp.replace(cache)
    except OSError as e:
        if verbose:
            print(f'layout: cache write failed: {e}', file=sys.stderr)
    return syms


def our_data_symbols(pdb_path, pe, names, module=None):
    """{name: VA} for the named file-scope statics in OUR build, resolved
    live through the build PDB + the emu PE wrapper's section table (never a
    hard-coded ours-side VA -- fix 2).  names may be a single string or an
    iterable.  module is the owning TU's obj-stem substring tiebreak
    (e.g. 'CSwitchCDStatus') needed whenever the same static name exists in
    more than one TU -- without it an ambiguous name raises loudly rather
    than guessing (a silently wrong address would fake an EQUAL).  A name
    with no S_LDATA32 storage record raises KeyError loudly too."""
    single = isinstance(names, str)
    wanted = [names] if single else list(names)
    syms = load_pdb_data_symbols(pdb_path)
    out = {}
    for name in wanted:
        hits = {(s, so) for (m, n), (s, so) in syms.items()
                if n == name and (module is None or module in m)}
        if not hits:
            raise KeyError(f'no S_LDATA32 storage record for {name!r}'
                           + (f' in module ~{module!r}' if module else '')
                           + f' in {pdb_path}')
        if len(hits) > 1:
            raise KeyError(f'{name!r} is ambiguous'
                           + (f' even in module ~{module!r}' if module else '')
                           + f': {sorted(hits)} -- pass module=')
        sec, off = hits.pop()
        if not 1 <= sec <= len(pe.sections):
            raise KeyError(f'{name}: section {sec} out of range '
                           f'({len(pe.sections)} sections)')
        out[name] = pe.image_base + pe.sections[sec - 1][1] + off
    return out[names] if single else out


# ------------------------------------------------------------------- join

def header_index(header_dir):
    """{class name: parsed record} for every class declared under header_dir.

    Each header file is parsed once; a class declared in several files keeps
    its first (declaration-order) occurrence.
    """
    idx = {}
    texts = [p.read_text(errors='replace') for p in sorted(Path(header_dir).glob('*.h'))]
    sizes = {m[1]: str(int(m[2], 0)) for t in texts                  # array sizes given by a macro
             for m in re.finditer(r'^#define\s+(\w+)\s+\(?(0x[0-9A-Fa-f]+|\d+)\)?\s*(?://.*)?$', t, re.M)}
    for t in texts:
        t = re.sub(r'\[([A-Za-z_]\w*)\]', lambda m: f'[{sizes.get(m[1], m[1])}]', t)
        for name, rec in parse_header_classes(t).items():
            idx.setdefault(name, rec)
    return idx


def _exe_member_types(texts, cls, warn, seen=None):
    """{member: (declared type, dims)} for cls, inherited members included
    (own members override same-named base members)."""
    seen = seen or set()
    if cls in seen:
        return {}
    seen = seen | {cls}
    rec = texts.get(cls)
    if rec is None:
        return {}
    out = {}
    for b in rec['bases']:
        out.update(_exe_member_types(texts, b, warn, seen))
    for _off, t, name, dims in rec['members']:
        out[name] = (t, dims)
    return out


def _member_ti(table, ti, name, seen=None):
    """PDB type index of member `name` in the class at ti: own fieldlist
    chain first, then base classes.  None if not found.  A base walked
    through _class_ti: derived records often carry empty fieldlists and
    a sizeof-0 forward-ref base ti (CProjectile84DAD4 -> ti 18618 has
    zero members and no fieldlist), so the raw bti finds nothing and
    every inherited member would miss -- resolving the base by name
    lands on the full definition (a stale duplicate is fine here: only
    the member TYPE index is wanted, offsets never come from this
    walk)."""
    seen = seen or set()
    if ti is None or ti in seen:
        return None
    seen = seen | {ti}
    rec = table['types'].get(str(ti), {})
    if rec.get('kind') != 'class':
        return None
    for fl in _fieldlist_chain(table, rec.get('fieldlist')):
        for _off, mti, mname in fl['members']:
            if mname == name:
                return mti
    for fl in _fieldlist_chain(table, rec.get('fieldlist')):
        for _off, bti in fl['bclasses']:
            hit = _member_ti(table, _class_ti(table, bti, seen), name, seen)
            if hit is not None:
                return hit
    return None


def _class_ti(table, ti, seen=None):
    """ti resolved through modifiers/typedefs to a class record index
    (None for pointers, arrays, builtins, enums).  A forward reference
    resolves by name to the full definition (the same lookup _tsize
    makes); unresolved, it returns None, not the fwdref -- a fwdref has
    no fieldlist, so _our_flat on it yields nothing and the nested join
    would silently degrade to the positional bridge."""
    seen = seen or set()
    if ti is None or ti in seen:
        return None
    seen = seen | {ti}
    rec = table['types'].get(str(ti))
    if rec is None:
        return None
    k = rec['kind']
    if k == 'class':
        if rec.get('sizeof'):
            return ti
        return _class_ti(table, table['classes'].get(rec.get('name')), seen)
    if k in ('modifier', 'typedef'):
        return _class_ti(table, rec.get('referent'), seen)
    return None


def _byte_map(texts, table, cls, ours_ti, warn, seen, sizeof=None):
    """{exe_offset: our_offset} byte map for cls, inherited members included.

    Shared members join by name at each side's own offsets; a member whose
    declared type is a class on both sides recurses, so nested layout drift
    (VC6 TString vs MSVC std::string shifting later members) bridges by the
    nested members' own offsets instead of assuming identical intra-member
    layout.  Member bytes no name covers fall back to the positional bridge
    (exe offset + i -> our offset + i): never worse than the pre-recursion
    join, and it hides no difference -- bytes neither side names are padding
    on both sides.  sizeof goes to the ours flatten: a derived record's own
    fieldlist is empty and its base ti a forward ref, so without the filter
    the base re-picks by name and lands on the stale record's offsets
    (CProjectile84DAD4's inherited members came out 0xC low).  Nested
    recursions pass the nested record's OWN sizeof instead of the outer
    one -- 436 means CProjectile, nothing to CSound.  Nested keys are
    clipped to the parent member's exe extent: an embedding can be smaller
    than the exe class itself (CProjectile carries a 0x1C CTypedPtrList
    where the exe CGameEffectList class is 0x2C, own members m_posNext..
    m_retry at +0x1C..+0x2C), and unclipped nested keys land on the bytes
    of the parent members that follow.
    """
    key = (cls, ours_ti)
    if key in seen:
        warn(f'{cls}: join cycle')
        return {}
    seen = seen | {key}
    exe = {n: (o, s) for n, o, s in _exe_flat(texts, cls, warn)}
    ours = {n: (o, s) for n, o, s in
            _our_flat(table, cls, warn, ti=ours_ti, sizeof=sizeof)}
    mtypes = _exe_member_types(texts, cls, warn)
    # The class's own (derived) members join first and win byte collisions
    # against inherited ones: a derived block re-documents drifted members at
    # their true absolute exe offsets (m_strikeRange 02A0 on
    # CProjectileExploding), and where a base comment claims the same byte
    # (base field_2A0/field_2A1 in CProjectileBAM), the derived comment is
    # the authoritative layout for this class -- the exe stores there hit the
    # derived member (0x52CCE0 ctor).
    own = ({n for _o, _t, n, _d in texts[cls]['members']}
           if cls in texts else set())

    def join(name, derived):
        eo, es = exe[name]
        if name not in ours:
            return
        oo, os_ = ours[name]
        if es is None or not os_:
            warn(f'{cls}.{name}: unknown size on one side '
                 f'(exe={es}, ours={os_}); skipped')
            return
        t, dims = mtypes.get(name, (None, ()))
        et = t.strip() if t else ''
        while et.startswith('const '):
            et = et[6:].strip()
        if not dims and et and not et.endswith(('*', '&')) \
                and not et.startswith('enum ') and et in texts:
            oti = _class_ti(table, _member_ti(table, ours_ti, name))
            if oti is not None:
                nsize = table['types'].get(str(oti), {}).get('sizeof')
                sub = _byte_map(texts, table, et, oti, warn, seen,
                                sizeof=nsize)
                for ie, io in sub.items():
                    if ie >= es:
                        # exe bytes past this member's exe extent belong to
                        # the NEXT parent member, not the embedded object
                        # (CProjectile's m_effectList embeds a plain 0x1C
                        # CTypedPtrList while the exe CGameEffectList class
                        # is 0x2C -- HandleList 0x4C0FA0 stores m_posNext/
                        # m_posCurrent at +0x1C/+0x20 on CGameSprite's lists
                        # 0x54FA/0x5526, exactly 0x2C apart, but
                        # DecodeProjectile's sparkle stores put
                        # m_nSparkleColour at proj+0x9A = list+0x1C; without
                        # the clip the nested m_posNext..m_retry keys
                        # 0x9A..0xA9 overrode the parent's own-member joins
                        # m_nSparkleColour 0x9A->0xB4, m_posExactX 0x9C->
                        # 0xB8, m_posExactY 0xA0->0xBC, m_deltaX 0xA4->0xC0,
                        # m_deltaY 0xA8->0xC4)
                        continue
                    if derived:                    # own members override
                        m[eo + ie] = oo + io
                    else:                          # inherited: fill gaps only
                        m.setdefault(eo + ie, oo + io)
        for i in range(min(es, os_)):
            m.setdefault(eo + i, oo + i)

    m = {}
    for name in exe:
        if name in own:
            join(name, True)
    for name in exe:
        if name not in own:
            join(name, False)
    return m


def field_map(cls, header_dir, pdb_path, verbose=False, sizeof=None):
    """{exe_offset: our_offset} (byte-granular per member) for cls.

    Divergent offsets not covered by a shared member pass through unchanged
    in run_case and surface as state diffs.  Members of class type join
    recursively (_byte_map), so nested layout drift bridges by the nested
    members' own offsets.  exe_only/ours_only list top-level members found
    on just one side.
    """
    warns = []

    def warn(msg):
        warns.append(msg)
        if verbose:
            print(f'field_map: {msg}', file=sys.stderr)

    texts = header_index(header_dir)
    table = load_pdb_types(pdb_path, verbose=verbose)
    ti = _pick_full_record(table, cls, sizeof, warn)
    m = _byte_map(texts, table, cls, ti, warn, set(), sizeof=sizeof)
    exe = {n for n, _o, _s in _exe_flat(texts, cls, warn)}
    ours = {n for n, _o, _s in
            _our_flat(table, cls, warn, ti=ti, sizeof=sizeof)}
    return FieldMap(m, sorted(exe - ours), sorted(ours - exe))
