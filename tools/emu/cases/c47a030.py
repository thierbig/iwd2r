"""0x47A030 CAreaFile::GetDataSize() -> DWORD.

Res-gate tail (exe listing 0x47a030-0x47a055): [this+0x4] pRes NULL ->
0; else call CResArea::Demand 0x402530 on pRes, NULL -> 0 (Release
skipped); else edi = [pRes+0x1c] m_nResSizeActual, call the shared
release thunk 0x4022b0 on pRes, return edi.  ours
(src/CGameArea.cpp:7212) is the same shape.  Demand/Release are
non-virtual, so the planted CResArea blob needs no vtable: both calls
are stubbed (real bodies hit the resource manager lists); the size
offset is the exe's annotated 0x1c ours-side-live via layout
(CRes::m_nResSizeActual), fold-asserted equal.  pRes is seeded per
side (exe frozen 0x4, ours live via layout) rather than through
CASE['members'] -- the exe-side layout parser does not walk the
CResHelper<T> template base.
"""

import struct
from pathlib import Path

EXE_DEMAND = 0x402530          # CResArea::Demand
EXE_RELEASE = 0x4022B0         # shared CRes release thunk
EXE_SIZE_OFF = 0x1C            # CRes::m_nResSizeActual

CASE = {
    'name': 'CAreaFile::GetDataSize',
    'short': 'res size gate: pRes/demand NULL -> 0 else size via Release',
    'exe': 0x47A030,
    'ours': 'CAreaFile::GetDataSize',
    'convention': 'thiscall',
    'this_class': 'CAreaFile',
    'this_size': 0x30,
    'members': (),
    'field_mapped': False,
    'extra': {
        'dem_orig': EXE_DEMAND,
        'dem_ours': ('map', '?Demand@CResArea@@QAEPAXXZ'),
        'rel_orig': EXE_RELEASE,
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    EXE_PRES_OFF = 0x4             # CResHelper<CResArea>::pRes
    pres_off = EXE_PRES_OFF
    size_off = EXE_SIZE_OFF
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pres_off = layout.our_offsets(pdb, 'CAreaFile')['pRes'][0]
        assert pres_off == EXE_PRES_OFF, hex(pres_off)
        size_off = layout.our_offsets(pdb, 'CRes')['m_nResSizeActual'][0]
        assert size_off == EXE_SIZE_OFF, hex(size_off)

    # stubbed Demand returns the data pointer (or NULL); stubbed
    # Release returns whatever the manager would -- both rets are
    # compared through the call stream, the size only through the
    # function's return
    m.add_stub({'name': 'CResArea::Demand', 'kind': 'code',
                'addr': addrs['dem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['demand']}})
    m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['rel_ret']}})

    res = 0
    if inp['res'] is not None:
        body = bytearray(size_off + 4)
        body[size_off:][:4] = struct.pack('<I', inp['size'] & 0xFFFFFFFF)
        res = m.preseed_heap(size_off + 4, bytes(body), 0)
    m.set_this(pres_off, struct.pack('<I', res))
    return m


SETS = {
    # no res object: 0 without touching Demand
    'no-res': dict(res=None, demand=0, size=0, rel_ret=0),
    # res present, not loaded: Demand NULL -> 0, Release must NOT run
    'demand-null': dict(res=1, demand=0, size=0x1234, rel_ret=0),
    # loaded: size passes through, Release runs once
    'loaded': dict(res=1, demand=0x10000, size=0x12345, rel_ret=1),
    # zero-size loaded res still releases and returns 0
    'size-zero': dict(res=1, demand=0x10000, size=0, rel_ret=0),
    # full-width size
    'size-max': dict(res=1, demand=0x10000, size=-1, rel_ret=-7),
}
