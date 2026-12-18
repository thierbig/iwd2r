"""0x547A00 CSearchBitmap::GetLOSCost(this, const CPoint& point,
const BYTE* terrainTable, SHORT& nTableIndex, BOOLEAN bVisbilityOutDoor)
-> BYTE (thiscall, ret 0x10).

nIndex = x + cx*y (0x547A0B-0x547A17) against cx*cy, signed (0x547A22
cmp / 0x547A24 jl).  Out of range: nTableIndex = 8, terrainTable[8]
(0x547A30-0x547A35).  In range, m_pDynamicCost[nIndex] & 0x81:
0x80 -> index bVisbilityOutDoor ? 8 : 0 (0x547A7B-0x547A92); bit 0 set
(0x01 and 0x81) -> 8 (0x547A99-0x547AA7); else m_resSearch.GetBitCount(1)
== 8 (0x547AB3) picks GetPixelValue(x, y, 1) >> 4 (0x547AC9-0x547AD2),
otherwise the raw pixel (0x547AF1).  Both CVidBitmap calls are stubbed
(thiscall on `this`, ret 4 / ret 0xC).

No set drives a negative x or y: the exe reads before m_pDynamicCost
there (the UB our port guards, src/CSearchBitmap.cpp), so the exe side
would read garbage.  Grid is 4 x 3 (12 dynamic-cost cells).
"""

import struct

CX, CY = 4, 3

CASE = {
    'name': 'CSearchBitmap::GetLOSCost',
    'short': 'SearchBitmap::GetLOSCost',
    'exe': 0x547A00,
    'ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_GridSquareDimensions'),
    'field_mapped': True,
    'extra': {
        'bits_orig': 0x7B2E90,
        'bits_ours': ('map', '?GetBitCount@CVidBitmap@@QAEFH@Z'),
        'pix_orig': 0x7B30C0,
        'pix_ours': ('map', '?GetPixelValue@CVidBitmap@@QAEEHHE@Z'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0xF4)
    pt = blk_alloc(8)
    table = blk_alloc(0x100)
    idx = blk_alloc(4)
    vis = blk_alloc(4)
    dyn = blk_alloc(CX * CY)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF4,
                [('point', pt, 8, 'ref'), ('terrainTable', table, 0x100, 'ref'),
                 ('nTableIndex', idx, 4, 'ref'),
                 ('bVisbilityOutDoor', vis, 4, 'val')])
    m.set_arg('point', 0, struct.pack('<ii', *inp['pt']))
    m.set_arg('terrainTable', 0, bytes((i * 7 + 3) & 0xFF for i in range(0x100)))
    m.set_arg('nTableIndex', 0, struct.pack('<i', 0x7777))
    m.set_arg('bVisbilityOutDoor', 0, struct.pack('<I', inp.get('vis', 0)))
    cells = bytearray(CX * CY)
    for k, v in inp.get('cells', {}).items():
        cells[k] = v
    m.uc.mem_write(dyn, bytes(cells))
    m.set_this(off['m_pDynamicCost'], struct.pack('<I', dyn))
    m.set_this(off['m_GridSquareDimensions'], struct.pack('<ii', CX, CY))
    m.add_stub({'name': 'CVidBitmap::GetBitCount', 'kind': 'code',
                'addr': addrs['bits_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('bits', 8)}})
    m.add_stub({'name': 'CVidBitmap::GetPixelValue', 'kind': 'code',
                'addr': addrs['pix_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                'default': {'ret': inp.get('pix', 0)}})
    return m


SETS = {
    # 0x80, outdoor visibility -> index 8
    'set1-80-outdoor': dict(pt=(1, 1), cells={5: 0x80}, vis=1),
    # 0x80, indoor -> index 0
    'set2-80-indoor': dict(pt=(1, 1), cells={5: 0x80}, vis=0),
    # bit 0 only -> blocked, index 8
    'set3-01-blocked': dict(pt=(2, 0), cells={2: 0x01}),
    # 0x81: & 0x81 != 0x80, bit 0 set -> index 8
    'set4-81-blocked': dict(pt=(3, 2), cells={11: 0xFF}, vis=1),
    # neither bit, 8-bit search map: pixel >> 4 (last cell)
    'set5-free-8bit': dict(pt=(3, 2), cells={11: 0x7E}, bits=8, pix=0xA7),
    # neither bit, 4-bit search map: raw pixel (origin cell)
    'set6-free-4bit': dict(pt=(0, 0), cells={0: 0x00}, bits=4, pix=0x0D),
    # index == cx*cy (0, cy): out-of-range arm, index 8
    'set7-oob-row': dict(pt=(0, CY), cells={0: 0x80}, vis=0),
    # x == cx on row 0 wraps to cell (0, 1) in the buffer, as the exe does
    'set8-x-wrap': dict(pt=(CX, 0), cells={4: 0x80}, vis=0),
    # far out of range, both coordinates positive
    'set9-oob-far': dict(pt=(1000, 1000), vis=1),
}
