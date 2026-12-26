"""0x4012E0 CResWED::GetTileList(UINT nLayer), differential emu.

16 bytes, thiscall, ret 4.  Exe (0x4012E0 listing): !m_bParsed
([ecx+0x68], 0x4012e0-e9) -> NULL; nLayer ([esp+4]) unsigned >=
[hdr+8] nLayers (0x4012ef-f6, jb) -> NULL; pLayer = m_pLayers
([ecx+0x54]) + nLayer*0x18 (0x4012fd-303); return hdr +
[pLayer+0x14] nOffsetToTileList (0x401303-309).  Ours
(src/CResWED.cpp GetTileList) is the same two guards and the same
expression (BalDataTypes.h: nOffsetToTileList 0x14, stride 0x18),
so the c4011c0 shared fixture serves both sides.

Fixture: this = zeroed 0x6C block; header block (nLayers at +8),
two layer entries whose own nOffsetToTileList differ, no list
payload planted (the return is the computed pointer, BLK_PTR
reset).  No calls.  Sets: first layer's offset, second layer's own
offset, origin, unparsed, layer OOB, huge layer index.
"""

import struct

CASE = {
    'name': 'CResWED::GetTileList',
    'short': 'ResWED::GetTileList',
    'exe': 0x4012E0,
    'ours': ('map', '?GetTileList@CResWED@@QAEPAGI@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('m_bParsed', 'm_pHeader', 'm_pLayers'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

NLAYERS = 2
OFFS = (0x2000, 0x3000)   # per-layer nOffsetToTileList


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    header = blk_alloc(0x2C)
    layers = blk_alloc(NLAYERS * 0x18)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nLayer', blk_alloc(4), 4, 'val')])
    m.set_arg('nLayer', 0, struct.pack('<I', inp['layer'] & 0xFFFFFFFF))

    m.uc.mem_write(header + 8, struct.pack('<I', inp['nlayers']))
    for i, o in enumerate(OFFS):
        m.uc.mem_write(layers + i * 0x18 + 0x14, struct.pack('<I', o))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pHeader'], struct.pack('<I', header))
    m.uc.mem_write(this + off['m_pLayers'], struct.pack('<I', layers))
    return m


def S():
    return dict(parsed=1, nlayers=NLAYERS)


SETS = {
    # hit: hdr + 0x2000
    'gtl-layer0': dict(S(), layer=0),
    # second layer's own offset: hdr + 0x3000
    'gtl-layer1': dict(S(), layer=1),
    # origin: hdr + 0x2000
    'gtl-origin': dict(S(), layer=0),
    # unparsed: NULL before any deref
    'gtl-unparsed': dict(S(), parsed=0, layer=0),
    # layer == nLayers -> NULL
    'gtl-layer-oob': dict(S(), layer=NLAYERS),
    # huge layer index -> NULL
    'gtl-layer-huge': dict(S(), layer=0x20000000),
}
