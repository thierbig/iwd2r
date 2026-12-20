"""0x553740 CVisibilityMap::SetAreaExplored differential case.

Shape (exe 0x553740, thiscall, no args beyond this, ret $0):
  void CVisibilityMap::SetAreaExplored()
  - loop nTile = 0 .. m_nWidth*m_nHeight (bound recomputed each iteration),
    body is the INLINED SetTileExplored: guard nTile<0 (js -> UtilAssert
    0x780C00, line 2281 + string 0x8ae758) and nTile < m_nMapSize
    ([edi+0xA]) then m_pMap[nTile] |= 0x80.
  - ours keeps SetTileExplored as a real helper (CVisibility.cpp:1503,
    same assert line 2281); the loop bound is m_nWidth * m_nHeight there
    too.  Only the non-assert path is in sets.

  THE ASSERT ARM IS NOT IN SETS (donor c5525c0 rationale): a set with
  nTile >= m_nMapSize (e.g. m_nWidth*m_nHeight > m_nMapSize) drives the
  noreturn UtilAssert on both sides, but the annotation args differ --
  orig (2281, 0x8ae758, 0x8ae7e0, ...) vs ours (2281, our .rdata, ...);
  evidence.py refuses a case with any DIFF.  Every set keeps
  m_nWidth*m_nHeight <= m_nMapSize so the guard never fires.

Fixture (donor c5525c0 this-planting): this = blk_alloc(0x60), a 32-byte
tile block, m_pMap planted with it, w/h/mapSize via ctx['off'] (LIVE
offsets, never pinned: exe m_pMap 0 / m_nWidth 6 / m_nHeight 8 /
m_nMapSize 0xA).

Sets: pattern (scattered 0x80/0x7F/0xFF/0x00 bytes, all 24 tiles pass the
guard), zero-size (w*h = 0 -> loop skipped, tiles untouched), size-bigger
(m_nMapSize 24 > w*h 9 -> tiles 9..23 untouched), single (1x1 map).
"""
import struct

CASE = {
    'name': 'CVisibilityMap::SetAreaExplored',
    'short': 'VisMap::SetAreaExplored',
    'exe': 0x553740,
    'ours': 'CVisibilityMap::SetAreaExplored',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_nWidth', 'm_nHeight', 'm_nMapSize'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    tiles = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [])
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', tiles))
    m.set_this(ctx['off'][side]['m_nWidth'], struct.pack('<h', inp['w']))
    m.set_this(ctx['off'][side]['m_nHeight'], struct.pack('<h', inp['h']))
    m.set_this(ctx['off'][side]['m_nMapSize'], struct.pack('<i', inp['size']))
    m.uc.mem_write(tiles, inp['tiles'])
    return m


def T(**kv):
    """32-byte tile block with scattered non-zero bytes (keys tN = index N)."""
    b = bytearray(32)
    for k, v in kv.items():
        b[int(k[1:])] = v
    return bytes(b)


W = dict(w=6, h=4, size=24)

SETS = {
    # all 24 tiles guarded in: 0x00|0x80 -> 0x80, 0x7f -> 0xff, 0x80 -> 0x80,
    # 0xff -> 0xff, every other 0x00 -> 0x80
    'pattern':     dict(W, tiles=T(t0=0x00, t5=0x7f, t9=0x80, t23=0xff)),
    # w*h == 0: the loop body never runs, block stays untouched
    'zero-size':   dict(w=0, h=0, size=0, tiles=T(t0=0x80)),
    # m_nMapSize 24 > w*h 9: tiles 0..8 pass the guard, 9..23 untouched
    'size-bigger': dict(w=3, h=3, size=24, tiles=T(t3=0x7f, t9=0xff)),
    # 1x1 map: only tile 0 touched
    'single':      dict(w=1, h=1, size=1, tiles=T(t0=0x40)),
}
