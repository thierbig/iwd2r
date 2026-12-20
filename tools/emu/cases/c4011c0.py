"""0x4011C0 CResWED::GetTileData(UINT nLayer, int nXTile, int nYTile),
differential emu.

95 bytes, thiscall, ret 0xC.  Exe (0x4011C0 listing): !m_bParsed
([ecx+0x68]) -> NULL (0x4011C0-C7); nLayer ([esp+0xC]) >= m_pHeader->
nLayers ([edi+8], unsigned jae 0x4011D3) -> NULL; nXTile ([esp+0x10])
signed < 0 (0x4011D9-E4) -> NULL; pLayer = m_pLayers ([ecx+0x54]) +
nLayer*0x18 (0x4011DE-E1); nYTile ([esp+0x14]) signed < 0 -> NULL
(0x4011E6-EC); nXTile >= word pLayer[0] nTilesAcross (0x4011F0-F5)
-> NULL; nYTile >= word pLayer[2] nTilesDown (0x4011FA-0x401201) ->
NULL; return m_pHeader + [pLayer+0x10] nOffsetToTileData +
10 * (nTilesAcross * nYTile + nXTile) (0x401203-0x401211: imul
eax,esi; add edx; lea edx,[eax+eax*4]; lea eax,[eax+edx*2]; add edi)
-- sizeof(WED_TILEDATA) = 10.  Ours (src/CResWED.cpp GetTileData
3-arg) is the same expression written as sizeof*nXTile +
sizeof*nYTile*nTilesAcross; ours' WED_LAYERHEADER fields sit at the
exe's frozen offsets (BalDataTypes.h: nTilesAcross 0, nTilesDown 2,
nOffsetToTileData 0x10, stride 0x18), so one shared-shaped fixture
serves both sides.

Fixture: this = zeroed 0x6C block; header block (nLayers at +8),
two layer entries (each its own w/h/data offset, offsets relative to
the header block), NO tile-data bytes planted -- the return value is
the computed pointer itself and both sides run on identical block
addresses (BLK_PTR reset).  No calls.  Sets: hit mid-grid, unparsed,
layer OOB, x/y negative, x/y at the exclusive upper bounds, origin,
second layer's own geometry, huge x.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResWED::GetTileData',
    'short': 'ResWED::GetTileData(x,y)',
    'exe': 0x4011C0,
    'ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('m_bParsed', 'm_pHeader', 'm_pLayers'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

NLAYERS = 2


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    header = blk_alloc(0x2C)
    layers = blk_alloc(NLAYERS * 0x18)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nLayer', blk_alloc(4), 4, 'val'),
                 ('nXTile', blk_alloc(4), 4, 'val'),
                 ('nYTile', blk_alloc(4), 4, 'val')])
    m.set_arg('nLayer', 0, struct.pack('<I', inp['layer'] & 0xFFFFFFFF))
    m.set_arg('nXTile', 0, struct.pack('<i', inp['x']))
    m.set_arg('nYTile', 0, struct.pack('<i', inp['y']))

    m.uc.mem_write(header + 8, struct.pack('<I', inp['nlayers']))
    for i, (w, h, doff) in enumerate(inp['layers']):
        m.uc.mem_write(layers + i * 0x18 + 0, struct.pack('<HH', w, h))
        m.uc.mem_write(layers + i * 0x18 + 0x10, struct.pack('<I', doff))

    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pHeader'], struct.pack('<I', header))
    m.uc.mem_write(this + off['m_pLayers'], struct.pack('<I', layers))
    return m


L2 = [(16, 12, 0x100), (8, 4, 0x2000)]   # per-layer (across, down, data off)


def S():
    return dict(parsed=1, nlayers=NLAYERS, layers=L2)


SETS = {
    # hit mid-grid: header + 0x100 + 10*(16*7 + 5)
    'gt-xy-mid': dict(S(), layer=0, x=5, y=7),
    # origin: data offset base
    'gt-xy-origin': dict(S(), layer=0, x=0, y=0),
    # last tile of the row-major grid: x = w-1, y = h-1
    'gt-xy-last': dict(S(), layer=0, x=15, y=11),
    # unparsed: NULL before any deref
    'gt-unparsed': dict(S(), parsed=0, layer=0, x=0, y=0),
    # layer OOB (unsigned compare): nLayer == nLayers
    'gt-layer-oob': dict(S(), layer=2, x=0, y=0),
    # x negative -> NULL
    'gt-x-negative': dict(S(), layer=0, x=-1, y=3),
    # y negative -> NULL
    'gt-y-negative': dict(S(), layer=0, x=3, y=-1),
    # x == nTilesAcross (exclusive bound) -> NULL
    'gt-x-at-bound': dict(S(), layer=0, x=16, y=3),
    # y == nTilesDown -> NULL
    'gt-y-at-bound': dict(S(), layer=0, x=3, y=12),
    # second layer's own geometry: header + 0x2000 + 10*(8*3 + 2)
    'gt-layer1': dict(S(), layer=1, x=2, y=3),
    # huge x (still < 2^31) -> NULL
    'gt-x-huge': dict(S(), layer=0, x=0x40000000, y=0),
}
