"""0x5526E0 CVisibilityMap::GetTileCode differential case.

Shape (exe 0x5526E0, thiscall, ret $0x8):
  void CVisibilityMap::GetTileCode(SHORT n64x64Tile, TILE_CODE& tileCode)
  - exe INLINES GetBossTile: half = m_nWidth/2 (cdq/sub/sar), boss =
    2*((n64x64Tile % half) + (n64x64Tile / half) * m_nWidth) (two idiv
    ebp, shl 1); ours keeps GetBossTile a real helper (CVisibility.cpp:1486,
    same formula) -- NATIVE call on ours' side, not stubbed, not compared.
  - bCheckRight = (boss+1) % m_nWidth != 0 (arg1 stack slot reused as the
    scratch after arg1 is consumed); bCheckDown = boss+m_nWidth <
    m_nWidth*m_nHeight (setl at the recomputed multiply).
  - CSingleLock(&m_critSect, FALSE) + Lock(INFINITE) + Unlock around four
    GetSubTileCode arms: tileNW always; tileNE under bCheckRight;
    tileSW/tileSE under bCheckDown (+bCheckRight for SE).  Writes
    [tileCode+0..3] as bytes, Unlock twice (explicit + inlined dtor).
  - GetSubTileCode (0x5525C0, emu-verified donor c5525c0) runs NATIVELY on
    both sides -- exe calls it directly, ours calls its own helper; not
    stubbed, not compared.  Its assert (nTile < 0 || nTile >= w*h) must
    never fire: every set keeps all fetched indices < m_nWidth*m_nHeight
    (tileNW needs boss < w*h; then bCheckDown follows from boss < w*h for
    even w, and odd-w sets pick t with boss+w < w*h explicitly).
  - ours' IsTileVisible/IsTileExplored guard out-of-range indices with
    m_nMapSize (return FALSE), so GetSubTileCode(boss) touching boss+w+1
    past the map is defined behavior on both sides.

  ARMS NOT IN SETS:
  - bCheckRight FALSE is UNREACHABLE in defined behavior: (boss+1) % w == 0
    needs 2*((t%half)+(t/half)*w) == w-1 (mod w); for even w the left side
    is even and w-1 odd -> impossible; for odd w it forces t%half == half
    -> impossible.  ours computes the same predicate, so the dead arm
    agrees by construction.
  - n64x64Tile < 0 or beyond the tile grid: idiv/negative boss -> the
    GetSubTileCode assert (noreturn; annotation args differ per side,
    donor c5525c0 rationale -- evidence.py refuses any DIFF).
  - m_nMapSize != w*h: GetSubTileCode's assert uses w*h while
    IsTileVisible guards m_nMapSize; size < w*h can assert mid-call, so
    every set keeps m_nMapSize == m_nWidth*m_nHeight.

Fixture (donor c5525c0 this-planting + c5c9300 lock plant): this =
blk_alloc(0x60), 32-byte tile block planted as m_pMap, 4-byte TILE_CODE
out block PRE-FILLED 0xAA/0xBB/0xCC/0xDD (the skip-down arm must leave
SW/SE as planted on both sides -- pinning the skip, not a zero), word arg
cell for n64x64Tile, ref lane for tileCode.  Lock path per c5c9300: exe
calls the CSingleLock trio directly (ctor 0x7E6CBB / Lock 0x7E6CE2 /
Unlock 0x7E6CF7, Unlock twice per exit); ours dispatches Lock/Unlock
through the critSect's VTABLE -- fake vtable planted at m_critSect on
BOTH sides via ctx['off'][side]['m_critSect'] (identical bytes; the exe
never derefs it because its CSingleLock is stubbed), Lock shim rets 1 so
ours' explicit Unlock runs, Unlock shim rets 0.

Sets: mid-4call (6x4, t=4 -> boss 14/second 20), left-col (t=0 -> boss 0),
last-tile-col (t=3 -> boss 12), odd-w-4call (5x3, t=0), odd-w-skip-down
(5x3, t=2 -> boss 10, second 15 >= w*h -> SW/SE keep the pre-fill), quad
(2x2, all four tiles fetched -> pins every TILE_CODE byte).
"""
import struct

CASE = {
    'name': 'CVisibilityMap::GetTileCode',
    'short': 'VisMap::GetTileCode',
    'exe': 0x5526E0,
    'ours': 'CVisibilityMap::GetTileCode',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_nWidth', 'm_nHeight', 'm_nMapSize'),
    'field_mapped': False,
    'extra': {
        # exe-only direct CSingleLock calls (stack lock object)
        'slctor_orig': 0x7E6CBB,    # CSingleLock::CSingleLock(&cs, FALSE)
        'sllock_orig': 0x7E6CE2,    # CSingleLock::Lock(INFINITE)
        'slunlock_orig': 0x7E6CF7,  # CSingleLock::Unlock (explicit + dtor)
    },
    'returns': 'void',
}

# shared vtable-slot stubs for ours' critSect dispatch (c5c9300 offsets;
# resolved from STUB_PAGE inside build() so no raw page literal lives here)
LOCKV_OFF = 0x180    # CCriticalSection::Lock shim (ours-only, inline_ok)
UNLOCKV_OFF = 0x190  # CCriticalSection::Unlock shim (ours-only, inline_ok)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x60)
    tiles = blk_alloc(0x20)
    tblk = blk_alloc(4)
    nblk = blk_alloc(4)
    mcsvt = blk_alloc(0x10)
    lockv = STUB_PAGE + LOCKV_OFF
    unlockv = STUB_PAGE + UNLOCKV_OFF

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60,
                [('n64x64Tile', nblk, 4, 'val'), ('tileCode', tblk, 4, 'ref')])
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', tiles))
    m.set_this(ctx['off'][side]['m_nWidth'], struct.pack('<h', inp['w']))
    m.set_this(ctx['off'][side]['m_nHeight'], struct.pack('<h', inp['h']))
    m.set_this(ctx['off'][side]['m_nMapSize'], struct.pack('<i', inp['size']))
    m.uc.mem_write(tiles, inp['tiles'])
    m.uc.mem_write(tblk, b'\xAA\xBB\xCC\xDD')
    m.uc.mem_write(nblk, struct.pack('<i', inp['t']))

    # lock path (c5c9300): fake critSect vtable planted on BOTH sides --
    # identical bytes keep the `this` block byte-equal; the exe never
    # derefs it because its CSingleLock trio is stubbed below.
    m.uc.mem_write(this + ctx['off'][side]['m_critSect'],
                   struct.pack('<I', mcsvt))
    m.uc.mem_write(mcsvt + 4, struct.pack('<I', lockv))
    m.uc.mem_write(mcsvt + 8, struct.pack('<I', unlockv))

    m.add_stub({
        'name': 'CSingleLock::CSingleLock',
        'kind': 'code', 'addr': addrs['slctor_orig'],
        'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    m.add_stub({
        'name': 'CSingleLock::Lock',
        'kind': 'code', 'addr': addrs['sllock_orig'],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 0}, 'inline_ok': True,   # exe ignores the result
    })
    m.add_stub({
        'name': 'CSingleLock::Unlock',
        'kind': 'code', 'addr': addrs['slunlock_orig'],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    m.add_stub({
        'name': 'CCriticalSection::Lock (shim vtable)',
        'kind': 'code', 'addr': lockv,
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 1}, 'inline_ok': True,   # acquired: ours' exits unlock
    })
    m.add_stub({
        'name': 'CCriticalSection::Unlock (shim vtable)',
        'kind': 'code', 'addr': unlockv,
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    return m


def T(**kv):
    """32-byte tile block with scattered non-zero bytes (keys tN = index N)."""
    b = bytearray(32)
    for k, v in kv.items():
        b[int(k[1:])] = v
    return bytes(b)


W = dict(w=6, h=4, size=24)

SETS = {
    # t=4: boss=14, second=20 -> four fetches (14,15,20,21)
    'mid-4call':       dict(W, t=4, tiles=T(t14=0x01, t15=0x02, t20=0x03, t21=0x05)),
    # t=0: boss=0, second=6 -> fetches (0,1,6,7)
    'left-col':        dict(W, t=0, tiles=T(t0=0x05, t1=0x03, t6=0x01, t7=0x02)),
    # t=3: boss=12, second=18 -> fetches (12,13,18,19), last tile column of row 0
    'last-tile-col':   dict(W, t=3, tiles=T(t12=0x02, t13=0x04, t18=0x01, t19=0x03)),
    # odd width, t=0: boss=0, second=5 -> fetches (0,1,5,6)
    'odd-w-4call':     dict(w=5, h=3, size=15, t=0,
                            tiles=T(t0=0x01, t1=0x02, t5=0x03, t6=0x04)),
    # odd width, t=2: boss=10, second=15 >= w*h -> bCheckDown FALSE,
    # only tileNW/tileNE fetched (10,11); SW/SE keep the 0xCC/0xDD pre-fill
    'odd-w-skip-down': dict(w=5, h=3, size=15, t=2, tiles=T(t10=0x04, t11=0x02)),
    # 2x2 map: boss=0, second=2 -> all four tiles fetched, pins every byte
    'quad':            dict(w=2, h=2, size=4, t=0,
                            tiles=T(t0=0x01, t1=0x02, t2=0x03, t3=0x04)),
}
