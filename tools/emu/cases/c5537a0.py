"""0x5537A0 CVisibilityMap::SetAreaUnexplored differential case.

Clone of c553740 (SetAreaExplored), same shape:
  void CVisibilityMap::SetAreaUnexplored()
  - exe 0x5537A0 thiscall, no args, ret $0: loop nTile = 0 ..
    m_nWidth*m_nHeight (bound recomputed each iteration), body is the
    INLINED SetTileUnexplored: guard nTile<0 (js -> UtilAssert 0x780C00,
    line 2288 + string 0x8ae7e0) and nTile < m_nMapSize ([edi+0xA]) then
    m_pMap[nTile] &= ~0x80.
  - ours keeps SetTileUnexplored as a real helper (CVisibility.cpp:1513,
    same assert line 2288); loop bound m_nWidth * m_nHeight there too.

  THE ASSERT ARM IS NOT IN SETS (donor c5525c0 rationale): a set with
  nTile >= m_nMapSize drives the noreturn UtilAssert on both sides but
  the annotation args differ (orig 2288 + 0x8ae7e0 + its .rdata vs ours
  2288 + our file's) -- evidence.py refuses a case with any DIFF.  Every
  set keeps m_nWidth*m_nHeight <= m_nMapSize.

Fixture: this = blk_alloc(0x60), 32-byte tile block planted as m_pMap,
w/h/mapSize via ctx['off'] (LIVE offsets).

Sets: pattern (scattered bytes; 0x80 -> 0x00, 0xff -> 0x7f, 0x00 stays),
zero-size, size-bigger (tiles 9..23 untouched), single.
"""
import struct

CASE = {
    'name': 'CVisibilityMap::SetAreaUnexplored',
    'short': 'VisMap::SetAreaUnexplored',
    'exe': 0x5537A0,
    'ours': 'CVisibilityMap::SetAreaUnexplored',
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
    # all 24 tiles guarded in: 0x80 -> 0x00, 0xff -> 0x7f, 0x00 stays 0x00,
    # every other 0x00 -> 0x00
    'pattern':     dict(W, tiles=T(t0=0x80, t5=0xff, t9=0x00, t23=0x7f)),
    # w*h == 0: the loop body never runs, block stays untouched
    'zero-size':   dict(w=0, h=0, size=0, tiles=T(t0=0x80)),
    # m_nMapSize 24 > w*h 9: tiles 0..8 pass the guard, 9..23 untouched
    'size-bigger': dict(w=3, h=3, size=24, tiles=T(t3=0xff, t9=0x80)),
    # 1x1 map: only tile 0 touched
    'single':      dict(w=1, h=1, size=1, tiles=T(t0=0xc0)),
}
