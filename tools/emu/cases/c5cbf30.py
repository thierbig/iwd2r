"""0x5CBF30 CVRamPool::ClearAll -- differential emu case.

exe: thiscall, no stack args, void (eax is the walking byte offset at
exit, not a return value).  Listing /tmp/task113/5CBF30.asm; ours
src/CInfinity.cpp:877-889 `// 0x5CBF30`.  Shape: m_nVTiles [ecx+0]
(jle skip, signed); loop over m_pTileDefs [ecx+8], stride 0xC
(TileDefinition = {nTile +0, nRefCount +4, pTileSet +8}): non-NULL
pTileSet -> [[pTileSet+0xB4] + nTile*4] +0x64 m_nVRamTile = -1
(0x5CBF57); then nTile=-1 (0x5CBF61, +0), pTileSet=NULL (0x5CBF6B,
+8), nRefCount=0 (0x5CBF72, +4).  No free, no pool reset -- the
caller-side tail lives in DetachSurfaces 0x5CBF90 and the dtor
0x5CBE00, which inline this loop byte-identically (c5cbf90/c5cbe00).

Ours is the same loop, same store order (m_nVRamTile, nTile,
pTileSet, nRefCount) -- all four writes land in the compared write
lanes, so the case pins both the field reads and the store order.

Layouts (row 6 c5cb090 literals, re-confirmed here): CVRamPool =
{m_nVTiles +0, m_pSurfaces +4, m_pTileDefs +8}; ours' header declares
the same order (src/CInfinity.h:129-131); the case still reads ours'
live PDB offsets per side.  CInfTileSet +0xB4 m_pResTiles;
CResInfTile +0x64 m_nVRamTile (header static_assert pins).

Fixture (c5cb090/c5cbf90 pattern, no stubs): pool blob {m_nVTiles,
m_pSurfaces=0xDEAD (never read), m_pTileDefs}; a CInfTileSet DATA
blob (only +0xB4 m_pResTiles matters); a 4-entry res pointer array;
res blobs (sizeof 0x72, fake vptr, seeded m_nVRamTile=7 so the -1
write is visible); defs[4]: occupied slots carry {nTile=res index,
nRefCount=2, pTileSet=blob}, free slots {-1, 0, 0}.

Sets:
  A-mixed        4 defs, occupied 0 and 2, free 1 and 3
  B-all-occupied 2 defs, both occupied (nTiles 1 and 3)
  C-empty        m_nVTiles=0, defs non-NULL -> loop skipped, no writes
"""

CASE = {
    'name': 'CVRamPool::ClearAll',
    'short': 'ClearAll: reset every tile def, backlink m_nVRamTile=-1',
    'exe': 0x5CBF30,
    'ours': 'CVRamPool::ClearAll',
    'convention': 'thiscall',
    'this_class': 'CVRamPool',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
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
    defs = blk_alloc(12 * POOL_DEFS)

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
}
