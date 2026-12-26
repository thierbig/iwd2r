"""0x76BCD0 CSpawnPoint::IsVisible(CGameArea*) (thiscall, 76B) vs ours.

exe: inlines CVisibilityMap::PointToTile -- y/[0x84EDD7] (SQUARE_SIZEY=32,
.const byte, exe 0x84EDD6/7 = 0x20/0x20 confirmed) times m_nWidth
(word [pArea+0x860+6]) plus x/[0x84EDD6] (SQUARE_SIZEX), then calls the
real IsTileVisible 0x553C00 (bounds vs [ecx+0xA] m_nMapSize, reads
m_pMap[nIndex] & 0x3F, neg/sbb BOOL normalize) and ands the BOOLEAN to 0xFF.
ours: src/CSpawn.cpp calls real CVisibilityMap::PointToTile (0x84A9B0-ish
map symbol, same math) + IsTileVisible -- both run unstubbed on their own
side; non-stub calls carry no record so the inline-vs-call difference is
invisible to the comparison, and the real implementations are exercised
end-to-end (including ours' port of 0x553C00).

Fixture: CVisibilityMap at pArea+0x860 with m_pMap -> a planted 64B block,
m_nWidth = 16, m_nMapSize = 256.  Sets drive the index into the visible
byte (bit<6 set), an explored-only byte (0x80 -> vis mask 0) and a negative
index (y = -40 truncates to -1, times 16 = -16 -> bounds-fail arm).
"""
import struct

CASE = {
    'name': 'CSpawnPoint::IsVisible', 'short': 'IsVisible',
    'exe': 0x76BCD0,
    'ours': ('map', '?IsVisible@CSpawnPoint@@QAEHPAVCGameArea@@@Z'),
    'convention': 'thiscall', 'this_class': 'CSpawnPoint',
    'this_size': 0x10, 'members': ('mLocation',),
    'field_mapped': True, 'returns': 'u32',
    'extra': {},
}

# px/py -> PointToTile index (width 16); map byte planted per index
SETS = {
    'visible':   {'px': 1184, 'py': 0, 'idx': 37, 'byte': 0x01},
    'invisible': {'px': 1600, 'py': 0, 'idx': 50, 'byte': 0x80},
    'oob-neg':   {'px': 0, 'py': -40, 'idx': None, 'byte': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pab = blk_alloc(0x900)
    visb = blk_alloc(64)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', pab, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', pab))

    import layout
    from pathlib import Path
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_vis = 0x860
        off = {'m_pMap': 0, 'm_nWidth': 6, 'm_nMapSize': 0xA}
    else:
        off_vis = layout.our_offsets(pdb, 'CGameArea')['m_visibility'][0]
        off = {k: v[0] for k, v in
               layout.our_offsets(pdb, 'CVisibilityMap').items()
               if k in ('m_pMap', 'm_nWidth', 'm_nMapSize')}
    vb = pab + off_vis
    m.uc.mem_write(vb + off['m_pMap'], struct.pack('<I', visb))
    m.uc.mem_write(vb + off['m_nWidth'], struct.pack('<h', 16))
    m.uc.mem_write(vb + off['m_nMapSize'], struct.pack('<i', 256))
    if inp['idx'] is not None:
        m.uc.mem_write(visb + inp['idx'], struct.pack('<B', inp['byte']))

    offm = ctx['off'][side]
    m.uc.mem_write(this + offm['mLocation'],
                   struct.pack('<ii', inp['px'], inp['py']))
    return m
