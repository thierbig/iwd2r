"""0x5CBF90 CVRamPool::DetachSurfaces -- differential emu case.

exe: thiscall, no stack args, returns eax=1.  Listing
/tmp/task113/5CBF90.asm; ours src/CInfinity.cpp:891-907
`// 0x5CBF90`.  Shape: the exe's ClearAll loop is INLINED here
(0x5CBF9F-0x5CBFE0, byte-identical to the copy inside the dtor
0x5CBE00): for i in [0, [esi+0] m_nVTiles): pTileSet =
defs[i].pTileSet ([esi+8] m_pTileDefs + i*12 + 8); non-NULL ->
[[pTileSet+0xB4] + defs[i].nTile*4] +0x64 m_nVRamTile = -1
(0x5CBFB9); then slot stores nTile=-1 (0x5CBFC3, +0), pTileSet=NULL
(0x5CBFCD, +8), nRefCount=0 (0x5CBFD4, +4).  Tail: free(m_pTileDefs)
via 0x7E9689 when non-NULL (0x5CBFEA, caller `add esp,4`), then
m_pTileDefs=NULL (0x5CBFF2), m_pSurfaces=NULL (0x5CBFF6, +4),
m_nVTiles=0 (0x5CBFF9), eax=1 (0x5CBFFC).

Ours: ClearAll() called OUT-OF-LINE (`NOTE: Uninline.` marker) --
the call-stream compare only counts stub hits, so the inlining
asymmetry compares EQUAL (c5caf50 EmptyTile rule); the store order
matches arm-for-arm (ClearAll: m_nVRamTile, nTile, pTileSet,
nRefCount; tail: free, m_pTileDefs=NULL, m_pSurfaces=NULL,
m_nVTiles=0).

Layouts (row 6 c5cb090 literals, re-confirmed here): CVRamPool =
{m_nVTiles +0, m_pSurfaces +4, m_pTileDefs +8} -- ours' header
declares the same order (src/CInfinity.h:129-131) so the write
lanes align by address; the case still reads ours' live PDB offsets
per side.  TileDefinition = {nTile +0, nRefCount +4, pTileSet +8}.

free stubbed both sides, no real heap: exe helper 0x7E9689 (cdecl,
caller pops), ours' UCRT import slot; 'free' action records the
pointer (c4297c0/c5caf50 pattern).

Fixture (c5cb090 pattern): pool blob {m_nVTiles, m_pSurfaces=0xDEAD
(written NULL, never read), m_pTileDefs}; a CInfTileSet DATA blob
(only +0xB4 m_pResTiles matters); a 4-entry res pointer array; res
blobs (sizeof 0x72, fake vptr, seeded m_nVRamTile=7 so the -1 write
is visible); defs[4]: occupied slots carry {nTile=res index,
nRefCount=2, pTileSet=blob}, free slots {-1, 0, 0}.

Sets:
  A-mixed        4 defs, occupied 0 and 2, free 1 and 3
  B-all-occupied 2 defs, both occupied (nTiles 1 and 3)
  C-empty        m_nVTiles=0, defs non-NULL -> loop skipped, free
                 still fires, tail resets, eax=1
  D-null-defs    m_nVTiles=0, defs NULL -> free skipped too
                 (0x5CBFE7 je), tail resets only, eax=1
"""

CASE = {
    'name': 'CVRamPool::DetachSurfaces',
    'short': 'DetachSurfaces: inlined ClearAll loop + free + pool '
             'reset, TRUE',
    'exe': 0x5CBF90,
    'ours': 'CVRamPool::DetachSurfaces',
    'convention': 'thiscall',
    'this_class': 'CVRamPool',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'free_orig': 0x7E9689},
}

# Ours locks the pool of video memory tiles (VRamPoolGuard); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

TILE_SIZE = 0x72   # src/CInfinity.h static_assert sizeof(CResInfTile)
POOL_DEFS = 4
TS_BLOB = 0xC0     # CInfTileSet data blob; only +0xB4 m_pResTiles used


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    pool = blk_alloc(CASE['this_size'])
    tsblob = blk_alloc(TS_BLOB)
    arr = blk_alloc(16)
    res0 = blk_alloc(TILE_SIZE)
    res2 = blk_alloc(TILE_SIZE)
    defs = 0 if inp.get('defsnull') else blk_alloc(12 * POOL_DEFS)

    m = Machine(side, pe, addrs[side], 'thiscall', pool, CASE['this_size'], [])

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        d_nvt, d_surf, d_defs = 0x0, 0x4, 0x8
        d_ntile, d_nref, d_ptset = 0x0, 0x4, 0x8
        off_arr, off_vram = 0xB4, 0x64
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        po = layout.our_offsets(pdb, 'CVRamPool')
        d_nvt = po['m_nVTiles'][0]
        d_surf = po['m_pSurfaces'][0]
        d_defs = po['m_pTileDefs'][0]
        td = layout.our_offsets(pdb, 'TileDefinition')
        d_ntile = td['nTile'][0]
        d_nref = td['nRefCount'][0]
        d_ptset = td['pTileSet'][0]
        ts = layout.our_offsets(pdb, 'CInfTileSet')
        off_arr = ts['m_pResTiles'][0]
        ti = layout.our_offsets(pdb, 'CResInfTile')
        off_vram = ti['m_nVRamTile'][0]

    m.uc.mem_write(tsblob + off_arr, p('<I', arr))
    m.uc.mem_write(arr, p('<II', res0, res2))
    for res in (res0, res2):
        m.uc.mem_write(res, p('<I', res))          # fake vptr, never called
        m.uc.mem_write(res + off_vram, p('<i', 7))

    m.uc.mem_write(pool + d_nvt, p('<i', inp['nvt']))
    m.uc.mem_write(pool + d_surf, p('<I', 0xDEADBEEF))
    if defs:
        m.uc.mem_write(pool + d_defs, p('<I', defs))
        free = set(inp['free'])
        occupied = {i: (0 if i % 2 == 0 else 1) for i in range(inp['nvt'])
                    if i not in free}
        for i in range(POOL_DEFS):
            if i in occupied:
                m.uc.mem_write(defs + 12 * i + d_ntile,
                               p('<iii', occupied[i], 2, tsblob))
            else:
                m.uc.mem_write(defs + 12 * i + d_ntile, p('<iii', -1, 0, 0))

    # free(m_pTileDefs): exe helper 0x7E9689 (caller pops); ours' UCRT
    # import slot; 'free' action records the pointer, no real heap.
    if side == 'orig':
        m.add_stub({'name': 'free', 'kind': 'code',
                    'addr': addrs['free_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    else:
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': pe.import_slots()['free'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    'A-mixed': dict(nvt=4, free=[1, 3]),
    'B-all-occupied': dict(nvt=2, free=[]),
    'C-empty': dict(nvt=0, free=[]),
    'D-null-defs': dict(nvt=0, free=[], defsnull=True),
}
