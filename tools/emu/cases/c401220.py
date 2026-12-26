"""0x401220 CResWED::GetTileData(UINT nLayer, int nTile), differential emu.

78 bytes, thiscall, ret 8.  Exe (0x401220 listing): same prologue as
the 3-arg overload -- !m_bParsed ([ecx+0x68]) -> NULL; nLayer
([esp+0xC]) unsigned >= m_pHeader->nLayers ([edi+8], 0x401224-26) ->
NULL; pLayer = m_pLayers ([ecx+0x54]) + nLayer*0x18; nTile
([esp+0x10]) signed < 0 (0x401229-34) -> NULL; nTile >= imul
nTilesAcross(word pLayer[0]) * nTilesDown(word pLayer[2])
(0x401236-0x401244) -> NULL; return m_pHeader + [pLayer+0x10] +
10 * nTile (0x401246-0x40124D: lea ecx,[eax+eax*4]; lea
eax,[ecx+ecx*2]; add esi; add eax,[edx+0x10]) -- sizeof(WED_TILEDATA)
= 10.  Ours (src/CResWED.cpp GetTileData 2-arg) writes the same
product bound and stride; ours' WED_LAYERHEADER fields sit at the
exe's frozen offsets (BalDataTypes.h), so one shared-shaped fixture
serves both sides.

Fixture identical to c4011c0.py: this = zeroed 0x6C block, header
block (nLayers at +8), two layer entries with their own geometry
(w, h, data offset).  No calls, no tile-data bytes -- the return is
the computed pointer.  Sets: hit mid, origin, last tile
(w*h-1), unparsed, layer OOB, negative, tile == w*h, zero-dimension
layer (w*h == 0 rejects everything), second layer.
"""

import struct

CASE = {
    'name': 'CResWED::GetTileData',
    'short': 'ResWED::GetTileData(n)',
    'exe': 0x401220,
    'ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IH@Z'),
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
                 ('nTile', blk_alloc(4), 4, 'val')])
    m.set_arg('nLayer', 0, struct.pack('<I', inp['layer'] & 0xFFFFFFFF))
    m.set_arg('nTile', 0, struct.pack('<i', inp['tile']))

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
    # hit mid: header + 0x100 + 10*67
    'gt2-mid': dict(S(), layer=0, tile=67),
    # origin
    'gt2-origin': dict(S(), layer=0, tile=0),
    # last tile: w*h - 1 = 191
    'gt2-last': dict(S(), layer=0, tile=191),
    # unparsed -> NULL
    'gt2-unparsed': dict(S(), parsed=0, layer=0, tile=0),
    # layer OOB
    'gt2-layer-oob': dict(S(), layer=2, tile=0),
    # negative tile -> NULL
    'gt2-negative': dict(S(), layer=0, tile=-1),
    # tile == w*h -> NULL
    'gt2-at-bound': dict(S(), layer=0, tile=192),
    # huge tile -> NULL
    'gt2-huge': dict(S(), layer=0, tile=0x40000000),
    # second layer's geometry: header + 0x2000 + 10*15
    'gt2-layer1': dict(S(), layer=1, tile=15),
    # zero-dimension layer rejects every tile
    'gt2-zero-dim': dict(S(), layer=0, tile=0,
                         layers=[(0, 12, 0x100), (8, 4, 0x2000)]),
}
