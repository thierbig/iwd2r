"""0x553C30 CVisibilityMap::SetAreaVisible differential case.

Clone of c553740 (SetAreaExplored) plus one BOOLEAN scalar lane:
  void CVisibilityMap::SetAreaVisible(BOOLEAN bVisible)
  - exe 0x553C30 thiscall, one arg, ret $0x4: m_pMap loaded ONCE before
    the loop; per iteration `cmp bl,1 / jne` picks the arm -- bl==1:
    m_pMap[n] |= 0x3F (VISIBILITY_MASK), else: m_pMap[n] &= 0xC0.  No
    per-tile guard here (no m_nMapSize assert, unlike the SetTile*
    helpers) -- only the loop bound w*h.
  - ours (CVisibility.cpp:1289) is the same loop with
    `if (bVisible == TRUE)`; TRUE is 1, so bVisible=2 lands in the
    `&= ~VISIBILITY_MASK` arm on BOTH sides (exe jne vs ours ==1).

Fixture: this = blk_alloc(0x60), 32-byte tile block planted as m_pMap,
w/h/mapSize via ctx['off'], one scalar lane bVisible.

Sets: on (|0x3F over scattered bytes), off (&0xC0), nonone (bVisible=2
-> and-arm, pins the ==TRUE comparison), zero-size (loop skipped).
"""
import struct

CASE = {
    'name': 'CVisibilityMap::SetAreaVisible',
    'short': 'VisMap::SetAreaVisible',
    'exe': 0x553C30,
    'ours': 'CVisibilityMap::SetAreaVisible',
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
    tiles = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('bVisible', nblk, 4, 'val')])
    m.uc.mem_write(nblk, struct.pack('<i', inp['bVisible']))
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
    # bl==1 -> |= 0x3F on all 24 tiles (fog nibbles drop to 0x3F max)
    'on':        dict(W, bVisible=1, tiles=T(t0=0x80, t5=0x7f, t9=0xc0, t23=0x00)),
    # bl==0 -> &= 0xC0 on all 24 tiles (0x80 bits survive, 0x3F bits drop)
    'off':       dict(W, bVisible=0, tiles=T(t0=0x80, t5=0x7f, t9=0xc0, t23=0xff)),
    # bVisible==2: exe `cmp bl,1 / jne` and ours `== TRUE` both take the
    # and-arm -- pins the exact ==1 comparison
    'nonone':    dict(W, bVisible=2, tiles=T(t0=0x80, t5=0x7f)),
    # w*h == 0: loop skipped, block untouched
    'zero-size': dict(w=0, h=0, size=0, bVisible=1, tiles=T(t0=0x80)),
}
