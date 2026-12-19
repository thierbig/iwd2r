"""0x5CBE00 CVRamPool::~CVRamPool -- differential emu case.

exe: thiscall, no stack args, returns VOID (plain `ret` at
0x5CBE6D, no eax store).  Listing /tmp/task113/5CBE00.asm; ours
src/CInfinity.cpp:836-841 `// 0x5CBE00`.  Shape: the exe's dtor is
the BYTE-IDENTICAL inlined twin of DetachSurfaces 0x5CBF90 minus
`mov eax,1` (clear loop 0x5CBE11-0x5CBE50 == 0x5CBF9F-0x5CBFE0:
for i in [0, [esi+0] m_nVTiles): pTileSet = defs[i].pTileSet
([esi+8] + i*12 + 8); non-NULL -> [[pTileSet+0xB4] +
defs[i].nTile*4] +0x64 m_nVRamTile = -1 (0x5CBE29); slot stores
nTile=-1 (0x5CBE33, +0), pTileSet=NULL (0x5CBE3D, +8), nRefCount=0
(0x5CBE44, +4).  Tail: free(m_pTileDefs) via 0x7E9689 when
non-NULL (0x5CBE5A, caller `add esp,4`) + m_pTileDefs=NULL
(0x5CBE62), then m_pSurfaces=NULL (0x5CBE66, +4), m_nVTiles=0
(0x5CBE69, +0).

Ours: the dtor calls DetachSurfaces() OUT-OF-LINE (`NOTE:
Uninline.`) which calls ClearAll() OUT-OF-LINE (`NOTE: Uninline.`).
Unregistered callee calls are IGNORED by the compare (c5caf50
EmptyTile rule) and both helpers are real ours-side code, so their
this/heap writes execute and compare naturally; the store order
matches arm-for-arm.  Ours' dtor ABI returns void like the exe.

Layouts (row 6 c5cb090 literals, re-confirmed in c5cbf90): CVRamPool
= {m_nVTiles +0, m_pSurfaces +4, m_pTileDefs +8} (src/CInfinity.h
129-131); TileDefinition = {nTile +0, nRefCount +4, pTileSet +8}.
The case reads ours' live PDB offsets per side.

free stubbed both sides, no real heap: exe helper 0x7E9689 (cdecl,
caller pops), ours' UCRT import slot; 'free' action records the
pointer (c5cbf90 pattern).

Sets (c5cbf90 twins):
  A-mixed        4 defs, occupied 0 and 2, free 1 and 3
  B-all-occupied 2 defs, both occupied (nTiles 1 and 3)
  C-empty        m_nVTiles=0, defs non-NULL -> loop skipped, free
                 still fires, tail resets
  D-null-defs    m_nVTiles=0, defs NULL -> free skipped too
                 (0x5CBE57 je), tail resets only
"""

CASE = {
    'name': 'CVRamPool::~CVRamPool',
    'short': 'dtor: inlined DetachSurfaces body (void tail), no eax',
    'exe': 0x5CBE00,
    'ours': 'CVRamPool::~CVRamPool',
    'convention': 'thiscall',
    'this_class': 'CVRamPool',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'free_orig': 0x7E9689},
}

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
    return m


SETS = {
    'A-mixed': dict(nvt=4, free=[1, 3]),
    'B-all-occupied': dict(nvt=2, free=[]),
    'C-empty': dict(nvt=0, free=[]),
    'D-null-defs': dict(nvt=0, free=[], defsnull=True),
}
