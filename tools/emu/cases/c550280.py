"""Differential case for CVariableHash::ClearAll (exe 0x550280).

Body shape (exe listing, /tmp/task121/550280.txt):
  for (int index = 0; index < m_nTableEntries; index++)
    if (m_hashEntries[index].GetName() != "")
      m_hashEntries[index] = CVariable();

  exe per non-empty entry (all inline in ClearAll):
    GetName 0x4EDA30 (sret) -> mov eax,[eax] (temp.m_pchData)
    strcmp 0x7E7A54(temp.m_pchData, "") -> setne -> je skip when empty
    inline CVariable ctor: _strncpy(temp+0x00, "", 0x20), zero stores
      (dword 0x2c first, then words 0x20/0x22, dwords 0x24/0x28/0x30),
      _strncpy(temp+0x34, "", 0x20)  [ctor shape per 0x452BD0-0x452C01]
    inline CVariable::operator=: dead self-compare guard, then
      _strncpy(E+0x00, S+0x00, 0x20), 6 field moves (E+0x20/0x22/0x24/
      0x28/0x2c/0x30 <- S), _strncpy(E+0x34, S+0x34, 0x20)

FINDING (fixed in src/FileFormat.h): the exe's CVariable ctor issues TWO
_strncpy calls (name 0x452BD1-0x452BDB, stringValue 0x452BF8-0x452C01)
plus explicit zero stores; ours' ctor relied on the implicit
CAreaVariable() memset(this, 0, sizeof(*this)) -- ours' compiled ClearAll
calls a real CVariable ctor (thunk to 0x815D40 = memset(this, 0, 0x54))
so the pre-fix call stream carries 2 strncpy per non-empty entry where
the exe carries 4.  The fix gives CAreaVariable the exe's ctor body
(strncpy m_name, zero stores, strncpy m_stringValue); CVariable is its
sole derived class and the compiler fuses base+derived into the same
2-strncpy shape the exe inlines.

Stream mapping:
- GetName runs REAL on both sides (exe 0x4EDA30 / ours via its thunk);
  the watched CString::CString(LPCTSTR) fires inside it (arg0 = entry+0
  address on both sides: exe pushes the entry value as LPCTSTR, ours
  passes &m_name).
- the clear decision: stubbed strcmp (exe in-image CRT 0x7E7A54) vs ours'
  CStringCompare -- same canonical -1/0/1 retvals, and the computed
  return drives the je/skip on both sides.
- strncpy stubs are RECORD-ONLY ('plain', no action): a raw 32-byte copy
  from the "" image literal would smear rodata past the NUL into the
  recorded writes (exe and ours images differ past that NUL), while the
  real _strncpy NUL-pads; those pad bytes are symmetric plumbing.  The
  FINDING lane is exactly these records: exe 4 per non-empty entry
  (2 ctor + 2 copy), ours pre-fix 2 (operator= only), post-fix 4.
- ours' ctor (memset pre-fix / strncpy pair post-fix) and operator= run
  REAL through their thunks; the exe's are inline.  Native field moves
  are unrecorded on both sides; the state lane still verifies the field
  clears (nonzero-fields set seeds entry+0x20/+0x28/+0x2C..0x33 and both
  sides must zero them through their copy paths).
- hidden CString::~CString (temp dtor) inline_ok both sides.
"""
import struct
from pathlib import Path

N_SLOTS = 6
ENTRY_STRIDE = 0x54        # sizeof CVariable (static_asserts pinned)
NAME_CAP = 32              # CVariable::m_name width at entry+0

EXE = {
    # exe CString/CRT helpers (frozen, listing-verified this session)
    'cspbd': 0x7FCC88,     # CString(LPCTSTR) (ret 4)
    'csdt': 0x7FCC1A,      # ~CString (ret 0)
    'scmp': 0x7E7A54,      # in-image CRT strcmp (cdecl, pop 0)
    'strncpy': 0x7E83A0,   # in-image CRT _strncpy (cdecl, pop 0)
}

OURS = {
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'scmp': ('map', '?CStringCompare@@YAHPBD0@Z'),
    'strncpy': ('import', 'strncpy'),
    'memset': ('import', 'memset'),
}

CASE = {
    'name': 'CVariableHash::ClearAll',
    'short': 'CVariableHash::ClearAll',
    'exe': 0x550280,
    'ours': ('map', '?ClearAll@CVariableHash@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,          # vptr + m_nTableEntries + m_hashEntries
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    entries = blk_alloc(N_SLOTS * ENTRY_STRIDE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: exe frozen (listing: this+4 table entries,
    # this+8 entry array -- matches the header exactly); ours live from
    # the build PDB (CVariableHashBase owns m_nTableEntries).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {}
        for cls in ('CVariableHash', 'CVariableHashBase'):
            try:
                offs.update(layout.our_offsets(pdb, cls))
            except KeyError:
                pass
        cnt_off = offs['m_nTableEntries'][0]
        ent_off = offs['m_hashEntries'][0]
    else:
        cnt_off, ent_off = 4, 8

    # hash table entries: m_name[32] at entry+0, NUL-terminated
    for i, nm in enumerate(inp['names']):
        if not nm:
            continue                     # leave zeros == empty slot
        b = nm.encode('latin-1')[:NAME_CAP - 1]
        m.uc.mem_write(entries + i * ENTRY_STRIDE, b + b'\0')
    # nonzero-fields seeds: type word +0x20, intValue +0x28, the unaligned
    # double +0x2C..0x33, stringValue +0x34
    for i, fields in enumerate(inp['fields']):
        if not fields:
            continue
        base = entries + i * ENTRY_STRIDE
        m.uc.mem_write(base + 0x20, struct.pack('<H', fields['type']))
        m.uc.mem_write(base + 0x28, struct.pack('<i', fields['iv']))
        m.uc.mem_write(base + 0x2C, struct.pack('<d', fields['fv']))
        sv = fields['sv'].encode('latin-1')[:NAME_CAP - 1]
        m.uc.mem_write(base + 0x34, sv + b'\0')

    m.uc.mem_write(this + cnt_off, struct.pack('<I', inp['count']))
    m.uc.mem_write(this + ent_off, struct.pack('<I', entries))

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    def watch(name, key, nargs, pop, **kw):
        stub(name, key, 'thiscall', nargs, pop, **kw)

    def sub(name, key, nargs, pop, **kw):
        stub(name, key, 'thiscall', nargs, pop, inline_ok=True, **kw)

    # --- watched, semantic stream -------------------------------------
    # GetName's CString(LPCTSTR): exe pushes the CVariable this VALUE as
    # LPCTSTR, ours passes &m_name == same entry address
    watch('CString::CString(LPCTSTR)', 'cspbd', 1, 4,
          action='assign_ecx', deref=False, ret='ecx')
    # the clear decision compare: strcmp(temp.m_pchData, "") both sides
    # (ours' CStringCompare canonical retval drives the same je)
    stub('strcmp', 'scmp', 'cdecl', 2, 0, action='strcmp',
         arg_cstr=[True, True])
    # ctor + copy strncpy records: record-only on both sides; ours goes
    # through the ucrt IAT (kind 'iat' writes the stub magic into the
    # slot so thunks land on the hook)
    stub('strncpy', 'strncpy', 'cdecl', 3, 0, action='plain',
         arg_cstr=[False, True, False],
         kind='iat' if side == 'ours' else 'code')
    # ours-only, PRE-FIX plumbing: the implicit CAreaVariable() base ctor
    # is memset(this, 0, sizeof(*this)) -- an unregistered import crashes
    # the emu.  inline_ok drops the record from ours' stream so the
    # pre-fix DIFF shows the true 2-vs-4 strncpy shape; post-fix ours'
    # ctor stops calling memset and this stub never fires.
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a['memset'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'plain', 'inline_ok': True,
                    'arg_cstr': [False, False, False]})

    # --- invisible CString plumbing ------------------------------------
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})

    return m


def _set(count, named, fields=None):
    names = [None] * N_SLOTS
    for i, nm in (named or {}).items():
        names[i % N_SLOTS] = nm
    fields_list = [None] * N_SLOTS
    for i, f in (fields or {}).items():
        fields_list[i % N_SLOTS] = f
    return {'count': count, 'names': names, 'fields': fields_list}


SETS = {
    # count 0: the loop guard skips everything (no compares at all)
    'empty-hash': _set(0, {}),
    # six entries, every name empty: 6 GetName temps + 6 compares, no
    # ctor/copy traffic
    'all-empty': _set(6, {}),
    # every entry named: 4 x (ctor 2 + copy 2) strncpy per side
    'all-named': _set(4, {0: 'IMOEN', 1: 'GORION', 2: 'ELDOTH',
                          3: 'AJANTIS'}),
    # clears at 0, 2, 5; skips at 1, 3, 4
    'mixed': _set(6, {0: 'IMOEN', 2: 'GORION', 5: 'ELDOTH'}),
    'first-only': _set(3, {0: 'IMOEN'}),
    'last-only': _set(3, {2: 'ELDOTH'}),
    # long (31-char) name through the compare and clear path
    'long-name': _set(2, {1: 'Q' * 31}),
    # seeded non-name fields: the clear must zero type/intValue/floatValue
    # through the copy path on both sides (state lane)
    'nonzero-fields': _set(2, {0: 'IMOEN'},
                           fields={0: {'type': 9, 'iv': 5,
                                       'fv': 50.0, 'sv': 'RESCAN'}}),
}
