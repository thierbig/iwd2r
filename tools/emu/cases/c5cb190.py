"""0x5CB190 CInfTileSet::DetachFromVRam -- differential emu case.

exe: thiscall, ret 4, (int nTile).  Listing /tmp/task113/5CB190.asm;
ours src/CInfinity.cpp `// 0x5CB190` (DetachFromVRam), same c5caf50
chassis as c5cb090 (identical block addresses both sides, stores
compared through the write lane).  Shape:

  guards -> 0x5CB24D fail arm eax=-1: pool [this+0xB0] NULL
            (0x5CB197), nTile<0 (0x5CB1A3), nTile>=m_nTiles
            [this+0xB8] (0x5CB1AB), tile m_pResTiles[nTile]
            [this+0xB4] NULL (0x5CB1C0), tile->m_nVRamTile
            [tile+0x64] < 0 (0x5CB1CB).
  0x5CB1D9 --defs[vram].nRefCount (def+4, stride 12 via
            lea eax,[eax+eax*2]).
  0x5CB1DB-0x5CB1F3 reload the decremented refcount;
            test/jg 0x5CB1F9 -> 0x5CB250 pop esi ret 4 (return the
            refcount when still > 0).
  else:     the exe INLINED CVRamPool::EmptyTile (0x5CB203-0x5CB241):
            re-read tile->m_nVRamTile, bounds -- <0 (0x5CB1FB, dead
            through this path, guard 5 rejected it) and >=
            [pool+0] m_nVTiles (0x5CB201) -> 0x5CB247; backpointer
            chain def.pTileSet [def+8] != NULL (0x5CB20B) ->
            def.nTile [def+0] -> pTileSet->m_pResTiles [ts+0xB4]
            [nTile] -> [tile+0x64] = -1 (0x5CB220, the OTHER set's
            tile unlinked); def wipe {nTile=-1 0x5CB22A,
            pTileSet=NULL 0x5CB234, nRefCount=0 0x5CB23F};
            xor eax,eax return 0 (0x5CB247).

Ours keeps EmptyTile out-of-line (real call) -- the call-stream
compare only counts stub hits, so the inlining asymmetry compares
EQUAL (c5caf50 EmptyTile rule) and the def/tile stores land in
identically-addressed blocks on both sides.

Fixture, per set (c5cb090 pattern): CInfTileSet this (m_pVRamPool/
m_pResTiles/m_nTiles via exe literals 0xB0/0xB4/0xB8 orig, LIVE
ours), a CVRamPool blob (m_nVTiles +0, m_pTileDefs +8), an 8-entry
TileDefinition array (stride 12), a CResInfTile tile blob (sizeof
0x72 static_assert; fake vptr at 0, m_nVRamTile/m_nVRamFlags LIVE),
and the m_pResTiles pointer array.  Unrelated defs carry
{nTile=40+i, nRefCount=2, pTileSet=0x1BADB002}; THE def (index
tile->m_nVRamTile, when >= 0) carries {nTile=arg, nRefCount,
pTileSet=this} -- the backpointer chain derefs only `this`, whose
m_pResTiles[arg] is the tile itself, so the empty path clears the
tile's own m_nVRamTile.  ptsetnull seeds def.pTileSet=NULL (skip
the backpointer clear, wipe still runs).  No stubs.

Returns 'u32': -1 guards, decremented refcount when > 0, 0 when
emptied or when the EmptyTile bounds check skips the wipe (the dec
already landed, so def.nRefCount reads 0 there).
"""

CASE = {
    'name': 'CInfTileSet::DetachFromVRam',
    'short': 'DetachFromVRam pool dissociation',
    'exe': 0x5CB190,
    'ours': 'CInfTileSet::DetachFromVRam',
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}

# Ours locks the pool of video memory tiles (VRamPoolGuard); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

# CResInfTile blob size: src/CInfinity.h static_assert sizeof == 0x72.
TILE_SIZE = 0x72
POOL_TILES = 8
OCC_PTSET = 0x1BADB002   # unrelated defs' pTileSet (nonzero fixture data)


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ntiles = max(inp['ntiles'], 1)
    arr = blk_alloc(4 * ntiles)
    tile = blk_alloc(TILE_SIZE)
    cell = blk_alloc(4)
    if inp.get('poolnull'):
        pool = defs = 0
    else:
        pool = blk_alloc(0x10)
        defs = blk_alloc(12 * POOL_TILES)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nTile', cell, 4, 'val')])
    m.uc.mem_write(cell, p('<i', inp['arg']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_pool, off_arr, off_n = 0xB0, 0xB4, 0xB8
        off_vram, off_flags = 0x64, 0x70
        d_nvt, d_defs = 0x0, 0x8
        d_ntile, d_nref, d_ptset = 0x0, 0x4, 0x8
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ts = layout.our_offsets(pdb, 'CInfTileSet')
        off_pool = ts['m_pVRamPool'][0]
        off_arr = ts['m_pResTiles'][0]
        off_n = ts['m_nTiles'][0]
        ti = layout.our_offsets(pdb, 'CResInfTile')
        off_vram = ti['m_nVRamTile'][0]
        off_flags = ti['m_nVRamFlags'][0]
        po = layout.our_offsets(pdb, 'CVRamPool')
        d_nvt, d_defs = po['m_nVTiles'][0], po['m_pTileDefs'][0]
        td = layout.our_offsets(pdb, 'TileDefinition')
        d_ntile = td['nTile'][0]
        d_nref = td['nRefCount'][0]
        d_ptset = td['pTileSet'][0]

    # CInfTileSet fields (pool left NULL when poolnull)
    m.uc.mem_write(this + off_arr, p('<I', arr))
    m.uc.mem_write(this + off_n, p('<i', inp['ntiles']))
    if not inp.get('poolnull'):
        m.uc.mem_write(this + off_pool, p('<I', pool))
        m.uc.mem_write(pool + d_nvt, p('<i', inp.get('nvt', POOL_TILES)))
        m.uc.mem_write(pool + d_defs, p('<I', defs))
        vram = inp['vram']
        # unrelated defs: occupied data, never derefed (pTileSet bogus)
        for i in range(POOL_TILES):
            if i == vram:
                continue
            m.uc.mem_write(defs + 12 * i + d_ntile,
                           p('<iii', 40 + i, 2, OCC_PTSET))
        # THE def this tile is attached to: {nTile=arg, nRefCount,
        # pTileSet=this (or NULL for the ptsetnull set)}.  Only seeded
        # for vram >= 0 -- the vram-negative guards never reach it.
        if vram >= 0:
            m.uc.mem_write(defs + 12 * vram + d_ntile,
                           p('<iii', inp['arg'], inp['refcount'],
                             0 if inp.get('ptsetnull') else this))

    # the tile: fake vptr at 0, seeded m_nVRamTile + all-ones flags byte
    m.uc.mem_write(tile, p('<I', tile))       # vptr = self (never called)
    m.uc.mem_write(tile + off_vram, p('<i', inp['vram']))
    m.uc.mem_write(tile + off_flags, p('<B', 0xFF))
    # m_pResTiles[nTile] -> the tile (or a NULL slot); only inside the
    # array bounds -- the OOB set must not spill past the block
    if 0 <= inp['arg'] < ntiles and not inp.get('tilenull'):
        m.uc.mem_write(arr + 4 * inp['arg'], p('<I', tile))
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    # pool NULL -> eax=-1 (0x5CB197)
    'A-pool-null': dict(poolnull=True, ntiles=1, arg=0, vram=-1,
                        refcount=0),
    # nTile < 0 -> eax=-1 (0x5CB1A3)
    'B-arg-negative': dict(ntiles=1, arg=-3, vram=-1, refcount=0),
    # nTile == m_nTiles -> eax=-1 (0x5CB1AB upper bound)
    'C-arg-oob': dict(ntiles=4, arg=4, vram=-1, refcount=0),
    # m_pResTiles[nTile] NULL -> eax=-1 (0x5CB1C0)
    'D-tile-null': dict(ntiles=1, arg=0, vram=4, refcount=1,
                        tilenull=True),
    # tile->m_nVRamTile < 0 (already detached) -> eax=-1 (0x5CB1CB)
    'E-vram-negative': dict(ntiles=1, arg=0, vram=-1, refcount=1),
    # refcount 2 -> dec -> 1 > 0 -> return 1, def otherwise untouched
    # (0x5CB1F9 jg -> 0x5CB250)
    'F-refcount-2-to-1': dict(ntiles=1, arg=0, vram=4, refcount=2),
    # refcount 1 -> dec -> 0 -> inlined EmptyTile: tile m_nVRamTile
    # -> -1 (0x5CB220), def wiped {-1,0,0} (0x5CB22A/34/3F), return 0
    'G-refcount-1-empty': dict(ntiles=1, arg=0, vram=4, refcount=1),
    # vram 6 >= m_nVTiles 4 -> EmptyTile bounds check skips the wipe;
    # the dec already landed (def.nRefCount reads 0), return 0
    # (0x5CB201 jge -> 0x5CB247)
    'H-vram-oob-pool': dict(ntiles=1, arg=0, vram=6, refcount=1, nvt=4),
    # def.pTileSet NULL -> backpointer clear skipped, def still wiped,
    # tile m_nVRamTile untouched, return 0 (0x5CB20B jz)
    'I-ptset-null': dict(ntiles=1, arg=0, vram=4, refcount=1,
                         ptsetnull=True),
}
