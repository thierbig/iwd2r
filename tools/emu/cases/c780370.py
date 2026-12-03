"""0x780370 CResMosaic::GetTileSize(this, BOOL bDoubleSize) -- tile size.

Evidence + exe disasm: header pointer at [ecx+0x50] (m_pHeader,
annotated /* 0050 */ in src/CResMosaic.h from this disasm), WORD at
header+0x10 (MOSAICHEADER::nTileSize, ChDataTypes.h), doubled when
bDoubleSize (`mov eax,ecx; shl eax,1`).  Ours (src/CResMosaic.cpp) is
the same shape on the +0x14-drifted CRes layout (m_pHeader 0x50->0x64),
seeded through ctx['off'][side]; field_mapped stays off (writes
nothing).  returns 'u16': the exe widens the doubling into clean EAX
while ours does `add ax,ax` with pointer noise in the upper half --
AX is the compared width on both sides, and the 0x8000 set pins the
u16 wrap parity (0x8000*2 == 0 in AX on both).
"""

import struct

CASE = {
    'name': 'CResMosaic::GetTileSize',
    'short': 'CResMosaic::GetTileSize',
    'exe': 0x780370,
    'ours': 'CResMosaic::GetTileSize',
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x68,          # covers our +0x14-drifted m_pHeader at 0x64
    'members': ('m_pHeader',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDoubleSize', a0, 4, 'val')])
    hdr = m.preseed_heap(0x12, b'\0' * 0x10 + struct.pack('<H', inp['size']), 0)
    m.set_this(ctx['off'][side]['m_pHeader'], struct.pack('<I', hdr))
    m.set_arg('bDoubleSize', 0, struct.pack('<I', inp['double']))
    return m


SETS = {
    'set1-single':   dict(double=0, size=0x30),
    'set2-double':   dict(double=1, size=0x30),
    'set3-wrap':     dict(double=1, size=0x8000),
}
