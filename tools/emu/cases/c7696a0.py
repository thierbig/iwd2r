"""0x7696A0 CSpawnPointArray::~CSpawnPointArray -- differential emu case.

exe 0x7696A0 (131B): SEH frame; vptr = 0x85C248; loop i in 0..m_nSize-1:
  edx = m_pData[i]; if (p) { push 1; call [p] (virtual scalar deleting dtor) };
then CPtrArray::SetSize(0, -1) TWICE (0x7FBC5F -- the nNewSize==0 arm:
  ??3(m_pData); m_pData = NULL; m_nMaxSize = 0; m_nSize = 0), then the base
~CPtrArray 0x7FB811 (vptr = 0x85FC88, ??3(m_pData)).

ours (src/CSpawn.cpp:1677): `~CSpawnPointArray() { Zark(); }` -- Zark
(:1732) is the same loop with `delete pPoint`, then RemoveAll() TWICE (the
"FIXME: One time is enough" comment); the implicit ~CArray base dtor
(compat/mfc_array.h:40 `~CArray() { RemoveAll(); }`) adds a third
idempotent RemoveAll.  ours calls Zark as a real callee (exe inlined it --
one-sided, no record, not stubbed).

Sets: 'empty' (count 0, m_pData NULL) and 'null-elem' (count 1, m_pData ->
a 1-slot block holding NULL) exercise the loop, the `test ecx,ecx / je`
skip arm, both SetSize calls and the base dtor.  The delete arm itself is
not driven (no planted vtable -- exe 0x76C1E0-shaped deleting dtors here
belong to CString-bearing classes); its shape is verified by inspection
(push 1; call [edx] == `delete pPoint`).

Stub: 'dl' operator delete, one-sided records (inline_ok) per c768FA0 --
exe ??3 is 1-arg (0x7FC984 `push [esp+4]; call free-thunk`), ours is
2-arg MSVC2022 (arity drift waived there).  SetSize runs REAL both sides
(no-op free for NULL m_pData; the 'null-elem' free of the data block hits
'dl').  ours' redundant third RemoveAll write pair and the exe base-dtor
vptr restore diverge in the write sequence but agree in final state.
"""

from pathlib import Path

import struct

CASE = {
    'name': 'CSpawnPointArray::~CSpawnPointArray',
    'short': 'SpawnPointArrayDtor',
    'exe': 0x7696A0,
    'ours': ('map', '??1CSpawnPointArray@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSpawnPointArray',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        # alloc/free, never compared (arity drift) -- c768FA0 precedent
        'dl': 0x7FC984,
        'dl_ours': ('import', 'free'),
    },
}

SETS = {
    'empty': {'data': 0},
    'null-elem': {'data': 1},
}

# exe CArray shape: vptr@0, m_pData@4, m_nSize@8, m_nMaxSize@0xC,
# m_nGrowBy@0x10, then CTypedPtrArray's mDefaultFacing@0x14 (CSpawn.h)
EXE_OFF = {'m_pData': 4, 'm_nSize': 8, 'm_nMaxSize': 0xC}
OURS_OFF = ('m_pData', 'm_nSize')


def build(side, inp, pe, addrs, ctx):
    # lazy: module must import without the emulation venv (test contract)
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from layout import our_offsets

    BLK_PTR[0] = BLK_LO
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    off = EXE_OFF if side == 'orig' else {
        k: our_offsets(pdb, 'CSpawnPointArray')[k][0] for k in OURS_OFF}

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    if inp['data']:
        # element block inside the zeroed this allocation -- a separate
        # blk_alloc block is not part of the machine's mapped set.
        data = this + 0x10
        m.uc.mem_write(this + off['m_pData'], struct.pack('<I', data))
    m.uc.mem_write(this + off['m_nSize'], struct.pack('<i', inp['data']))

    # delete: exe one-arg ??3 body 0x7FC984 (static CRT); ours compiles
    # ::operator delete to ILT -> jmp [__imp_free] (api-ms-win-crt-heap),
    # so hook the free import, not any ??3 body (??3@YAXPAXI@Z is never
    # called from this path).
    m.add_stub({'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'kind': 'code' if side == 'orig' else 'iat',
                'inline_ok': True})
    return m
