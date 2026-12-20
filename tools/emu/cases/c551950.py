"""0x551950 CVisibilityMap::ClimbWall - differential case.

Exe shape (annot /tmp/task131/annot/551950.txt): thiscall, ret 0x14.
  nTopYValue = max(ptEnd.y, 0)  -- VC6 dec/and idiom at 0x551961-0x551975:
     xor ebx,ebx; test eax(ptEnd.y),eax; setl bl; dec ebx; and ebx,eax
     (setl=1 when negative -> dec -> 0 -> 0&y = 0; setl=0 -> dec -> -1 -> y)
     == Ghidra `((int)y < 0) - 1 & y` == max(y,0). Ours matches.
  nCurrTile = ptStart.x + m_nWidth*ptStart.y (esi, 0x55196f-0x551977).
  switch(nHighest) via dec/je chain (0x55197f-0x55198d) == 1/2/3 with
  fallthrough (case3 -> case2 -> case1); default -> UtilAssert(0x14d, ...,
  "FALSE", 0) = our UTIL_ASSERT(FALSE) at line 333.
  Guard per arm k: ptStart.y - k >= nTopYValue (0x5519b0/0x5519f6/0x551a3f,
  signed jl skip). Mark: inlined SetTileVisible -- assert (nIndex<0 ||
  m_nMapSize<=nIndex) -> UtilAssert(0x8f7=2295, "Index into vis map out of
  range in SetTileVisible"), then m_pMap[nIndex] |= charId | 0x80.
  param_4 pVisibileTerrainTable is NEVER read (dead param).

Set exclusions (rationale):
  - nHighest not in {1,2,3} (default assert): UtilAssert annotation args differ
    per side (exe 0x780C00 vs our UTIL_ASSERT) -> evidence.py refuses the DIFF;
    same donor rationale as c5525c0.
  - OOB mark arms (negative nCurrTile - k*m_nWidth or >= m_nMapSize): fire the
    inlined SetTileVisible UtilAssert, same annotation-args problem. All sets
    keep every fired mark in [0, m_nMapSize).
  Note: max-vs-min ptEnd.y clamp divergence would only be observable when
  ptStart.y - k < 0 (i.e. inside the excluded OOB assert arms), so the clamp
  sets pin the value 0 without entering assert territory.
"""

CASE = {
    'name': 'CVisibilityMap::ClimbWall',
    'short': 'VisMap::ClimbWall',
    'exe': 0x551950,
    'ours': 'CVisibilityMap::ClimbWall',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_nWidth', 'm_nMapSize'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

W, H = 6, 6


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import struct
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    tiles = blk_alloc(W * H)
    pstart = blk_alloc(8)
    pend = blk_alloc(8)
    cblk = blk_alloc(4)
    tblk = blk_alloc(4)
    nblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('ptStart', pstart, 8, 'ref'), ('ptEnd', pend, 8, 'ref'),
                 ('charId', cblk, 4, 'val'), ('pTable', tblk, 4, 'ref'),
                 ('nHighest', nblk, 4, 'val')])
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', tiles))
    m.set_this(ctx['off'][side]['m_nWidth'], struct.pack('<h', W))
    m.set_this(ctx['off'][side]['m_nMapSize'], struct.pack('<i', W * H))
    m.uc.mem_write(tiles, bytes(W * H))
    sx, sy = inp['start']
    ex, ey = inp['end']
    m.uc.mem_write(pstart, struct.pack('<ii', sx, sy))
    m.uc.mem_write(pend, struct.pack('<ii', ex, ey))
    m.uc.mem_write(cblk, struct.pack('<I', 0x02))
    m.uc.mem_write(tblk, struct.pack('<I', 0))
    m.uc.mem_write(nblk, struct.pack('<I', inp['nHighest']))
    return m


SETS = {
    # nHighest=3, case-3 guard FALSE (5-2=3 < max(4,0)=4), case-2 ==, case-1 >:
    # marks tiles 33-6=27 and 33 only.
    'n3-partial': {'start': (3, 5), 'end': (0, 4), 'nHighest': 3},
    # nHighest=3, all guards true: marks 27-12=15, 21, 27.
    'n3-full': {'start': (3, 4), 'end': (0, 0), 'nHighest': 3},
    # nHighest=2: only case-2 + case-1 marks (14, 20).
    'n2': {'start': (2, 3), 'end': (0, 0), 'nHighest': 2},
    # nHighest=1: only case-1 mark (20).
    'n1': {'start': (2, 3), 'end': (0, 0), 'nHighest': 1},
    # ptEnd.y < 0: max(-2, 0) = 0 clamp (marks 27, 33 -- same as ptEnd.y=0).
    'ptend-neg-clamp': {'start': (3, 5), 'end': (0, -2), 'nHighest': 2},
    # ptStart.y == 0: case-3 (-2) and case-2 (-1) guards FALSE, case-1 (0) ==
    # TRUE -> single mark at nCurrTile=3.
    'row0-eq': {'start': (3, 0), 'end': (0, 0), 'nHighest': 3},
    # ptEnd.y > ptStart.y: all three guards FALSE -> no marks at all.
    'all-guards-false': {'start': (3, 2), 'end': (0, 3), 'nHighest': 3},
}
