"""0x547D30 CSearchBitmap::GetMobileCost(this, const CPoint& point,
const BYTE* terrainTable, BYTE personalSpace, BOOL bCheckBump) -> BYTE
(thiscall, ret 0x10).

Scans the inclusive clamped rect radius=(BYTE)personalSpace/2 - 1 ...
(0x547D5C-0x547D81: (u8 - 2) rounded-toward-zero halve; 0x547D7B-0x547D81
and 0x547D9D-0x547DAB the branchless max(pt-radius,0); 0x547D8C-0x547D94
and 0x547DB7-0x547DBF the min(pt+radius, cx/cy)) over
m_pDynamicCost[y*cx + x] (0x547DCD-0x547DDE; m_pDynamicCost exe this+0xBA,
cx 0xE6, cy 0xEA).  Arms (0x547DE4-0x547E04): (flags & 0x81) == 0x80 ->
terrainTable[0] (0x547E24-0x547E2A); flags & 1 -> terrainTable[8]
(0x547E32-0x547E36); flags & 0x70 -> terrainTable[8] (0x547E41);
bCheckBump && flags & 0xE -> terrainTable[8] (0x547DFD-0x547E50).  No arm
hits: falls out of both loops, xor al,al (0x547E1D).  The UTIL_ASSERT on
terrainTable (0x547D35-0x547D54) is undriven: no set passes NULL.

Because the rect is inclusive, y == cy (or x == cx in the last row) indexes
one row past the cx*cy dynamic-cost buffer (0x547E07 add eax,edx then
re-read).  Our port skips those cells (DEVIATION, src/CSearchBitmap.cpp),
so the sets there leave them without a flag that counts; the sentinel
block allocated right after the buffer holds the byte.
Pure memory function -- no stubs.  Grid is 4 x 3.
"""

import struct

CX, CY = 4, 3

CASE = {
    'name': 'CSearchBitmap::GetMobileCost',
    'short': 'SearchBitmap::GetMobileCost',
    'exe': 0x547D30,
    'ours': ('map', '?GetMobileCost@CSearchBitmap@@QAEEABVCPoint@@PBEEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_GridSquareDimensions'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0xF4)
    pt = blk_alloc(8)
    table = blk_alloc(0x100)
    ps = blk_alloc(4)
    bump = blk_alloc(4)
    dyn = blk_alloc(CX * CY)
    # sentinel read by the inclusive-rect wrap sets (index cx*cy + x)
    pad = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF4,
                [('point', pt, 8, 'ref'), ('terrainTable', table, 0x100, 'ref'),
                 ('personalSpace', ps, 4, 'val'),
                 ('bCheckBump', bump, 4, 'val')])
    m.set_arg('point', 0, struct.pack('<ii', *inp['pt']))
    m.set_arg('terrainTable', 0, bytes((i * 7 + 3) & 0xFF for i in range(0x100)))
    m.set_arg('personalSpace', 0, struct.pack('<I', inp.get('ps', 2)))
    m.set_arg('bCheckBump', 0, struct.pack('<I', inp.get('bump', 0)))
    cells = bytearray(CX * CY)
    for k, v in inp.get('cells', {}).items():
        cells[k] = v
    m.uc.mem_write(dyn, bytes(cells))
    pad_bytes = bytearray(0x20)
    pad_bytes[0] = inp.get('wrap', 0)
    m.uc.mem_write(pad, bytes(pad_bytes))
    m.set_this(off['m_pDynamicCost'], struct.pack('<I', dyn))
    m.set_this(off['m_GridSquareDimensions'], struct.pack('<ii', CX, CY))
    return m


SETS = {
    # (flags & 0x81) == 0x80 at the rect centre -> terrainTable[0]
    'set1-80': dict(pt=(1, 1), ps=2, cells={5: 0x80}),
    # bit 0 -> terrainTable[8]
    'set2-01': dict(pt=(2, 0), ps=2, cells={2: 0x01}),
    # 0x70 bits -> terrainTable[8]
    'set3-70': dict(pt=(3, 2), ps=4, cells={11: 0x40}),
    # bCheckBump with 0xE bits -> terrainTable[8]
    'set4-bump-0e': dict(pt=(1, 1), ps=2, cells={5: 0x04}, bump=1),
    # same flags, bCheckBump clear -> no arm, falls out -> 0
    'set5-nobump-0e': dict(pt=(1, 1), ps=2, cells={5: 0x04}, bump=0),
    # free cells everywhere -> 0
    'set6-free': dict(pt=(1, 1), ps=6),
    # radius 0 (ps == 2): only the exact cell is examined
    'set7-ps2-miss': dict(pt=(1, 1), ps=2, cells={5: 0x01}),
    # ps == 0 -> radius -1 -> empty rect -> 0
    'set8-ps0-empty': dict(pt=(1, 1), ps=0, cells={5: 0x80}),
    # ps == 255 -> radius 126, whole grid: first 0x80 wins -> table[0]
    'set9-ps255-sweep': dict(pt=(0, 0), ps=255, cells={6: 0x80}),
    # point far off the map, empty rect -> 0
    'set10-far': dict(pt=(1000, 1000), ps=6, cells={0: 0x80}),
    # negative point clamps to the grid corner
    'set11-negative': dict(pt=(-5, -5), ps=6, cells={0: 0x01}),
    # y == cy (wrap row): reads the sentinel (0x04), bump clear -> 0
    'set12-wrap-row-free': dict(pt=(0, CY), ps=2, wrap=0x04, bump=0),
    # x == cx (column past the row): the first cell of the next row
    'set13-wrap-column': dict(pt=(CX, 1), ps=2, cells={8: 0x01}),
    # y == cy, radius 1: the last row's cells still count
    'set14-wrap-row-above': dict(pt=(1, CY), ps=4, cells={9: 0x80}),
}
