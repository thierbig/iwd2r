"""Differential case for CVariableHash::CVariableHash(LONG) (exe 0x54FB40).

Body shape (exe listing, thiscall ret 4, nSize stack arg, ebp frame):
  [esi+4] = 0                                  -- 0x54FB69 (m_nTableEntries
                                                  pre-init; exe stores 0 here
                                                  FIRST, then nSize at the end)
  new = operator new[](0x54 * nSize)           -- 0x54FB7E push, 0x7FC95B call
  [this] = 0x84ECF4 vptr                       -- 0x54FB83 (ctor stores the
                                                  vptr itself -> vptr_norm)
  for each of nSize entries: inlined CVariable ctor (0x452BD0 shape:
    _strncpy(entry+0x00, "", 0x20), six zero stores,
    _strncpy(entry+0x34, "", 0x20))            -- 0x54FBA6..0x54FBDF
  m_hashEntries = new (or 0 on the unreachable alloc-fail arm, je 0x54FBEF)
  m_nTableEntries = nSize (reloaded from the arg slot, 0x54FBE6)
  returns this in EAX                          -- 0x54FBFA

FINDING (none this row): ours' port (src/CVariableHash.cpp:123-128,
compiled ??0CVariableHash@@QAE@H@Z) matches the exe shape stream-for-
stream: array new[] -> per-element real CVariable ctor (the row-8 fixed
2-strncpy shape, pairs 1:1 with the exe's inline ctor strncpy records) ->
m_hashEntries / m_nTableEntries stores -> returns this.

Accepted seams (same family as the row-8/9 hash fixtures):
  - exe stores [this+4] = 0 early (0x54FB69) and nSize at the end
    (0x54FBF6); ours stores nSize once (0x815E7E).  Write-SEQUENCE
    differs, final bytes identical -> EQUAL(state).
  - ours' frame is SEH-protected with a /GS cookie and the array-new
    mul carries the MSVC2022 cmovb overflow clamp (exe has neither);
    all stack/tib writes are dropped by keep() on both lanes.
  - the exe's alloc-fail arm (operator new returns 0) is unreachable:
    the stub allocator never returns 0 on either side.
  - exe's 0x54FB7F `[esp+0x24]=0` zeroes the EH trystate slot (E-0xC,
    the push -1), not the nSize arg slot -- ours' [ebp-4]=0 0x815E48 is
    the same state-variable store; nSize is reloaded from the untouched
    arg slot on both sides (exe 0x54FBE6, ours 0x815E6F).

Stream mapping:
- the per-element ctor strncpy records are record-only 'plain' (the
  source is the image's own "" literal; a raw copy would smear rodata
  past the NUL -- bump_new's zero-fill already gives both lanes the
  same post-copy bytes).  Exe: 2 inline records per element; ours: 2
  records per element through the real CVariable ctor (WSO IAT).
- the new-array pointer compares EQUAL by construction: both lanes
  bump-allocate 0x54*nSize at the same cursor offset, and the stored
  pointer lands in this+8 on both sides.
- vptr: the ctor stores the vptr itself on both sides (exe [esi]=
  0x84ECF4 0x54FB83, ours [edi]=own-image 0x815E27), so no pre-run
  seed and CASE['vptr_norm']=True drops the own-image pointer write on
  each lane; this+0 stays as the caller left it on both lanes.
- the 'this' block is seeded with garbage at this+4/this+8 pre-run on
  every set: the ctor must fully overwrite it (garbage values are
  never dereferenced by either side).
"""

EXE = {
    # exe CRT helpers (frozen, listing-verified this session)
    'strncpy': 0x7E83A0,   # in-image CRT _strncpy (cdecl, pop 0)
    'op_new': 0x7FC95B,    # operator new (cdecl, pop 0)
}

OURS = {
    'strncpy': ('import', 'strncpy'),          # ucrt IAT
    'op_new': ('map', '??_U@YAPAXI@Z'),        # operator new[] (pop 0)
}

CASE = {
    'name': 'CVariableHash::CVariableHash(LONG)',
    'short': 'CVariableHash::CVariableHash',
    'exe': 0x54FB40,
    'ours': ('map', '??0CVariableHash@@QAE@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,          # vptr + m_nTableEntries + m_hashEntries
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'ptr',         # ctor returns this in EAX (exe 0x54FBFA,
                              # ours 0x815E7C) -- compares via region
                              # normalization: 'this' on both lanes
    'vptr_norm': True,        # both ctors store the vptr themselves
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    nsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nsize', nsize_cell, 4, 'val')])
    m.uc.mem_write(nsize_cell, struct.pack('<I', inp['nsize']))
    # garbage in the uninitialized hash object: the ctor must overwrite
    # every field it owns (nothing dereferences these pre-run)
    m.uc.mem_write(this + 4, struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + 8, struct.pack('<I', 0xCAFEBABE))

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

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

    return m


import struct

SETS = {
    # nSize 0: alloc size 0 (stub returns non-null), no ctor loop
    'ctor-0': {'nsize': 0},
    'ctor-1': {'nsize': 1},
    'ctor-3': {'nsize': 3},
    'ctor-6': {'nsize': 6},
    'ctor-8': {'nsize': 8},
    'ctor-12': {'nsize': 12},
}
