"""Differential case for CVariableHash::Resize (exe 0x550920).

Body shape (exe listing, thiscall ret 4, nSize arg on the stack):
  old = m_hashEntries; oldCount = m_nTableEntries
  new = operator new[](0x54 * nSize)          -- 0x550946 push, 0x7FC95B call
  for each of nSize entries: inlined CVariable ctor (0x452BD0 shape:
    _strncpy(entry+0x00, "", 0x20), dword/word zero stores,
    _strncpy(entry+0x34, "", 0x20))          -- 0x55095B..0x5509AC
  m_hashEntries = new; m_nTableEntries = nSize
  for each of oldCount entries:               -- 0x5509C4..0x550A04
    GetName() temp; if (strcmp(temp, "") != 0) virtual AddKey(old[i])
    (empty-name skip arm); ~CString(temp)
  operator delete(old)                        -- 0x7FC984, caller add esp,4

  exe alloc-fail arm (operator new returns 0 -> keeps oldCount entries
  NULL and SKIPS the ctor loop) is not reachable: the stub allocator
  never returns 0 on either side (real MSVC operator new(0) also returns
  a non-null pointer).

FINDING (none this row): ours' port (src/CVariableHash.cpp:371-386,
compiled 0x817740) matches the exe shape stream-for-stream --
  array new[] -> per-element real CVariable ctor 0x815da0 (the row-8
  fixed 2-strncpy shape, pairs 1:1 with the exe's inline ctor strncpy
  records) -> stores -> rehash GetName/strcmp/~CString temp loop ->
  virtual AddKey -> sized scalar delete.
Two structural seams accepted up front:
  - ours' array-new adds a mul-overflow cmovb clamp (MSVC2022 guard) and
    ours' Resize frame is SEH-protected (stack/tib writes are dropped by
    keep(); the exe has no SEH frame here).
  - ours deletes through ??3@YAXPAXI@Z (sized, 2 args) where the exe's
    0x7FC984 is 1-arg -- the same one-name/per-side-nargs inline_ok
    pattern c433950 used; the old array's bytes are seeded identically
    and the free itself records nothing on either side.

Stream mapping:
- GetName runs REAL on both sides; the watched CString::CString(LPCTSTR)
  fires inside it (arg0 = entry address on both sides), the stubbed
  strcmp (temp.m_pchData, "") drives the skip arm, ~CString inline_ok.
- the per-element ctor strncpy records are record-only 'plain' (the
  source is the image's own "" literal; a raw copy would smear rodata
  past the NUL -- bump_new's zero-fill already gives both lanes the same
  post-copy bytes).  The pairing (exe inline ctor 2/element vs ours real
  ctor 2/element) is the row-8 fix holding for this caller.
- the rehash's virtual AddKey call is STUBBED on both sides
  (exe 0x54FC30 = base-vtable slot 0000, ours
  ?AddKey@CVariableHash@@UAEHAAVCVariable@@@Z): the real bodies deref
  g_pBaldurChitin->GetObjectGame()->field_1B84 (un-drivable global) and
  would Resize-recursively on collision -- the comparison here is WHICH
  entries get handed to AddKey (by-reference: exe pushes the entry
  ADDRESS, ours pushes the same entry address), not the probe itself.
- the new-array pointer compares EQUAL by construction: both lanes
  bump-allocate 0x54*nSize at the same cursor offset, and the stored
  pointer lands in this+8 on both sides.
- vtable seeding: exe [this] = 0x84ECF4 (base CVariableHash vtable,
  .rdata needle-scanned for the 0x550280 dword; slot 0000 = 0x54FC30
  AddKey, slot 0006 = 0x550920 -- exact ordinal match with ours'
  ??_7CVariableHash@@6B@ slots 0000->AddKey 0x816200,
  0006->Resize 0x817740).  Seeded pre-run, so no vptr write is recorded
  and norm_vptr is not needed.
"""
import struct
from pathlib import Path

N_SLOTS = 6
ENTRY_STRIDE = 0x54        # sizeof CVariable (static_asserts pinned)
NAME_CAP = 32              # CVariable::m_name width at entry+0

EXE = {
    # exe CString/CRT + hash helpers (frozen, listing-verified this session)
    'cspbd': 0x7FCC88,     # CString(LPCTSTR) (ret 4)
    'csdt': 0x7FCC1A,      # ~CString (ret 0)
    'scmp': 0x7E7A54,      # in-image CRT strcmp (cdecl, pop 0)
    'strncpy': 0x7E83A0,   # in-image CRT _strncpy (cdecl, pop 0)
    'op_new': 0x7FC95B,    # operator new (cdecl, pop 0)
    'op_del': 0x7FC984,    # operator delete (cdecl, pop 0)
    'addkey': 0x54FC30,    # base-vtable slot 0000 CVariableHash::AddKey
}

OURS = {
    'cspbd': ('map', '??0CString@@QAE@PBD@Z'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'scmp': ('map', '?CStringCompare@@YAHPBD0@Z'),
    'strncpy': ('import', 'strncpy'),
    'op_new': ('map', '??_U@YAPAXI@Z'),        # operator new[] (pop 0)
    'op_del': ('map', '??_V@YAXPAX@Z'),        # sized scalar delete (pop 0)
    'addkey': ('map', '?AddKey@CVariableHash@@UAEHAAVCVariable@@@Z'),
    'vtbl': ('map', '??_7CVariableHash@@6B@'),
}

CASE = {
    'name': 'CVariableHash::Resize',
    'short': 'CVariableHash::Resize',
    'exe': 0x550920,
    'ours': ('map', '?Resize@CVariableHash@@UAEXH@Z'),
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
    nsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nsize', nsize_cell, 4, 'val')])
    m.uc.mem_write(nsize_cell, struct.pack('<I', inp['nsize']))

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
        vptr = struct.pack('<I', a['vtbl'])
    else:
        cnt_off, ent_off = 4, 8
        vptr = struct.pack('<I', 0x84ECF4)   # exe base vtable (frozen)

    # seed [this] = base vtable: the rehash's AddKey call is a VIRTUAL
    # dispatch through slot 0000 on both sides.  Written pre-run, so no
    # vptr write is recorded (norm_vptr not needed).
    m.uc.mem_write(this, vptr)
    # hash table entries: m_name[32] at entry+0, NUL-terminated
    for i, nm in enumerate(inp['names']):
        if not nm:
            continue                     # leave zeros == empty slot
        b = nm.encode('latin-1')[:NAME_CAP - 1]
        m.uc.mem_write(entries + i * ENTRY_STRIDE, b + b'\0')
    # nonzero-fields seeds ride along unobserved: stubbed AddKey must not
    # touch them and neither side writes the old array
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
    # the rehash decision compare: strcmp(temp.m_pchData, "") both sides
    # (ours' CStringCompare canonical retval drives the same je)
    stub('strcmp', 'scmp', 'cdecl', 2, 0, action='strcmp',
         arg_cstr=[True, True])
    # ctor strncpy records: record-only on both sides; ours goes through
    # the ucrt IAT (kind 'iat' writes the stub magic into the slot so
    # thunks land on the hook)
    stub('strncpy', 'strncpy', 'cdecl', 3, 0, action='plain',
         arg_cstr=[False, True, False],
         kind='iat' if side == 'ours' else 'code')
    # array new[]: bump-allocate; the stored pointer compares by value
    # (same cursor offset on both lanes).  Deterministic stub, so the
    # exe's alloc-fail arm is not reachable (noted in the docstring).
    stub('operator new[]', 'op_new', 'cdecl', 1, 0, action='bump_new')
    # old-array free: one name, per-side nargs (exe 1-arg vs ours sized
    # 2-arg), inline_ok BOTH sides -- the arg-count mismatch is ABI
    # plumbing, and the free itself records nothing.
    stub('operator delete', 'op_del', 'cdecl',
         1 if side == 'orig' else 2, 0, action='free', inline_ok=True)
    # rehash virtual AddKey: stubbed BOTH sides (record-only, retval 0).
    # exe pushes the entry ADDRESS (CVariable&), ours pushes the same
    # entry address -- the 'which entries' comparison.
    stub('CVariableHash::AddKey', 'addkey', 'thiscall', 1, 4,
         action='free')

    # --- invisible CString plumbing ------------------------------------
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})

    return m


def _set(nsize, count, named=None, fields=None):
    names = [None] * N_SLOTS
    for i, nm in (named or {}).items():
        names[i % N_SLOTS] = nm
    fields_list = [None] * N_SLOTS
    for i, f in (fields or {}).items():
        fields_list[i % N_SLOTS] = f
    return {'nsize': nsize, 'count': count, 'names': names,
            'fields': fields_list}


SETS = {
    # nSize 0: alloc size 0 (stub returns non-null), no ctor loop, no
    # rehash (oldCount 0), old array freed
    'resize-0': _set(0, 0),
    # grow with an empty table: 12 ctor elements, no rehash traffic
    'grow-empty-table': _set(12, 0),
    # grow with seeded names but count 0: rehash guard skips them
    'count-0-names-seeded': _set(8, 0, named={0: 'IMOEN', 3: 'GORION'}),
    # grow 6 -> 12, every old entry named: 6 strcmp + 6 AddKey refs
    'grow-all-named': _set(12, 6, named={0: 'IMOEN', 1: 'GORION',
                                         2: 'ELDOTH', 3: 'AJANTIS',
                                         4: 'KIVAN', 5: 'XZAR'}),
    # grow 6 -> 8: AddKey at 0/2/5, skip arms at 1/3/4
    'grow-mixed': _set(8, 6, named={0: 'IMOEN', 2: 'GORION', 5: 'ELDOTH'}),
    # shrink 6 -> 2: the rehash still walks all oldCount entries
    'shrink': _set(2, 6, named={0: 'IMOEN', 4: 'KIVAN'}),
    # grow with all-empty old entries: 6 strcmp + 6 skip arms, 0 AddKey
    'grow-all-empty': _set(8, 6),
    # grow with seeded non-name fields: old entries must pass through
    # UNMODIFIED (stubbed AddKey writes nothing, state lane)
    'nonzero-fields': _set(8, 2, named={0: 'IMOEN', 1: 'GORION'},
                           fields={0: {'type': 9, 'iv': 5,
                                       'fv': 50.0, 'sv': 'RESCAN'},
                                   1: {'type': 3, 'iv': -7,
                                       'fv': -1.5, 'sv': 'LOCALS'}}),
}
