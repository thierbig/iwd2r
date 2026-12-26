"""0x5528B0 CVisibilityMap::Marshal differential case.

Shape (exe 0x5528B0, thiscall, two out-params, ret $0x8):
  void CVisibilityMap::Marshal(BYTE** pData, DWORD* pnData)
  - assert pData != NULL && pnData != NULL (exe 0x780C00, line 0x415=1045,
    string 0x8ae738) -- THE ASSERT ARM IS NOT IN SETS (donor c5525c0
    rationale: annotation args differ per side, evidence.py refuses any
    DIFF).
  - *pnData = (m_nMapSize + 7) / 8  (exe: add 7 / sar 3 at 0x5528EC);
    operator_new(0x7FC95B) for *pData; new==NULL -> *pData=NULL,
    *pnData=NULL, return (not drivable: the bump_new stub never fails).
  - bit loop: per byte nMaxBit = min(remaining, 8) (exe cmp/jle at
    0x55291F + test al/jbe 0x55292D), inlined IsTileExplored WITHOUT its
    assert (exe guard-only jl/jge at 0x552945/0x55294B; the loop already
    keeps 0 <= nTile < m_nMapSize so it never fires), bit k set when
    tile explored; byte -> (*pData)[nByte++].
  - ours (CVisibility.cpp:655) is the same shape with a real IsTileExplored
    helper; m_nMapSize is the only member read (w/h irrelevant here).

Fixture (donor c5525c0 this-planting): this = blk_alloc(0x60), m_nMapSize
planted via ctx['off'], tiles block planted as m_pMap, two 4-byte ref
lanes for the out-params.  operator_new stubbed bump_new on both sides
(exe 0x7FC95B / ours ??2@YAPAXI@Z): identical bump order -> identical
returned addresses, so the out block pointer compares equal.

Sets: pattern (scattered EXPLORED bits -> 0x01/0x02/0x80 across 3 bytes),
zero (m_nMapSize 0 -> pnData 0, no loop), one (single tile), ragged
(m_nMapSize 20: last byte only 4 bits), none-explored (all bytes 0x00,
pnData still 3).
"""
import struct

CASE = {
    'name': 'CVisibilityMap::Marshal',
    'short': 'VisMap::Marshal',
    'exe': 0x5528B0,
    'ours': 'CVisibilityMap::Marshal',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_nWidth', 'm_nHeight', 'm_nMapSize'),
    'field_mapped': False,
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    pblk = blk_alloc(4)
    nblk = blk_alloc(4)
    tiles = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('pData', pblk, 4, 'ref'), ('pnData', nblk, 4, 'ref')])
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', tiles))
    m.set_this(ctx['off'][side]['m_nMapSize'], struct.pack('<i', inp['size']))
    m.uc.mem_write(tiles, inp['tiles'])

    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    return m


def T(**kv):
    """32-byte tile block with scattered non-zero bytes (keys tN = index N)."""
    b = bytearray(32)
    for k, v in kv.items():
        b[int(k[1:])] = v
    return bytes(b)


W = dict(w=6, h=4, size=24)

SETS = {
    # tiles 0/9/23 explored -> out bytes 0x01 0x02 0x80, pnData 3
    'pattern':       dict(W, tiles=T(t0=0x80, t9=0x80, t23=0x80)),
    # m_nMapSize 0: pnData = 0, operator_new(0), loop skipped
    'zero':          dict(w=0, h=0, size=0, tiles=T(t0=0x80)),
    # one tile: one byte, bit 0
    'one':           dict(w=1, h=1, size=1, tiles=T(t0=0x80)),
    # (20 + 7) / 8 = 3 bytes; last byte only carries tiles 16..19
    'ragged':        dict(w=5, h=4, size=20, tiles=T(t0=0x80, t19=0x80)),
    # nothing explored: pnData 3, out bytes 0x00 0x00 0x00
    'none-explored': dict(W, tiles=T(t3=0x40, t11=0x7f)),
}
