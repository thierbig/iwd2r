"""0x552990 CVisibilityMap::Unmarshal differential case.

Shape (exe 0x552990, thiscall, in-array + length, ret $0x8):
  void CVisibilityMap::Unmarshal(BYTE* pData, DWORD nData)
  - assert pData != NULL && nData > 0 (exe 0x780C00, line 0x44c=1100) --
    THE ASSERT ARM IS NOT IN SETS (donor c5525c0 rationale: annotation
    args differ per side, evidence.py refuses any DIFF).
  - bit loop over m_nMapSize tiles: per byte nMaxBit = min(remaining, 8),
    byte = pData[nByte++], bit k set -> inlined SetTileExplored WITH its
    assert (line 0x8e9; never fires, the loop keeps 0 <= nTile <
    m_nMapSize); nData itself is never read by the loop.
  - KNOWN KEPT DIVERGENCE (not drivable): the exe's outer loop bound is
    UNSIGNED (`cmp esi,eax / jb` at 0x5529xx) while ours is the signed
    `while (nTile < m_nMapSize)` -- they differ only when m_nMapSize < 0,
    where the exe walks ~2^29 tiles and the emu run cannot terminate; a
    set cannot drive that arm without a timeout, so negative m_nMapSize
    stays out of SETS (same discipline as the assert arms).
  - ours (CVisibility.cpp:692) is the same shape with a real
    SetTileExplored helper.

Fixture (donor c5525c0 this-planting): this = blk_alloc(0x60), m_nMapSize
planted via ctx['off'], tiles block planted as m_pMap (zeroed -- the runs
WRITE it), a 4-byte ref lane carries the marshalled bytes, one val lane
nData.  No stubs (Unmarshal allocates nothing).

Sets: pattern (0x01/0x02/0x80 -> tiles 0/9/23 explored), zero-size
(m_nMapSize 0 -> loop skipped, block untouched), ragged (size 20: last
byte's high nibble ignored), allbits, sparse-mid.
"""
import struct

CASE = {
    'name': 'CVisibilityMap::Unmarshal',
    'short': 'VisMap::Unmarshal',
    'exe': 0x552990,
    'ours': 'CVisibilityMap::Unmarshal',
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
    nblk = blk_alloc(4)
    dblk = blk_alloc(4)
    tiles = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('pData', dblk, 4, 'ref'), ('nData', nblk, 4, 'val')])
    m.uc.mem_write(nblk, struct.pack('<I', inp['nData']))
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', tiles))
    m.set_this(ctx['off'][side]['m_nMapSize'], struct.pack('<i', inp['size']))
    m.uc.mem_write(tiles, bytes(32))
    m.uc.mem_write(dblk, inp['data'])
    return m


W = dict(w=6, h=4, size=24)

SETS = {
    # bytes 0x01/0x02/0x80 -> tiles 0/9/23 get the 0x80 flag
    'pattern':    dict(W, nData=3, data=bytes([0x01, 0x02, 0x80, 0x00])),
    # m_nMapSize 0: loop skipped, tile block stays zeroed (nData still >= 1)
    'zero-size':  dict(w=0, h=0, size=0, nData=1, data=bytes([0xff, 0, 0, 0])),
    # size 20: bytes 0..2 cover tiles 0..19; the last byte's high nibble is
    # never consumed (only 4 bits of byte 2)
    'ragged':     dict(w=5, h=4, size=20, nData=3,
                       data=bytes([0xff, 0xff, 0x0f, 0x00])),
    # all bits: every tile explored
    'allbits':    dict(W, nData=3, data=bytes([0xff, 0xff, 0xff, 0x00])),
    # sparse mid-map: tiles 4..7 and 19
    'sparse-mid': dict(W, nData=3, data=bytes([0xf0, 0x00, 0x08, 0x00])),
}
