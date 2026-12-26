"""0x5CB090 CInfTileSet::AttachToVRam -- differential emu case.

exe: thiscall, ret 4, (int nTile).  Listing /tmp/task113/5CB090.asm;
ours src/CInfinity.cpp `// 0x5CB090` (AttachToVRam) + its inlined
callee's out-of-line body (c5caf50 chassis: identical block addresses
both sides, stores compared through the write lane).  Shape:

  guards -> 0x5CB184 fail arm eax=-1: pool [this+0xB0] NULL
            (0x5CB09B), nTile<0 (0x5CB0AB), nTile>=m_nTiles
            [this+0xB8] (0x5CB0B3), tile m_pResTiles[nTile]
            [this+0xB4] NULL (0x5CB0C5).
  0x5CB0D1  esi = tile->m_nVRamTile [tile+0x64].
  attached (>= 0): ++defs[vramTile].nRefCount (0x5CB0D8-0x5CB0E4)
            -> 0x5CB159 reload-and-return the refcount (no flag
            clear on this arm).
  free (< 0): the exe INLINED CVRamPool::AssociateTile.  Its
            pTileSet==NULL arm (0x5CB0E9/0x5CB0EF) is dead through
            this call path (this was derefed at entry); pool count
            [pool+0] <= 0 -> 0x5CB147.  Free-slot loop 0x5CB0FD-
            0x5CB144 breaks on a found flag: the loop top tests it
            (0x5CB0FD mov ebp,[esp+0x18] / 0x5CB101 test ebp,ebp /
            0x5CB103 jne 0x5CB146) and the mark block sets it
            (0x5CB12F mov dword ptr [esp+0x18],1), so the FIRST
            free slot takes the stores {slot.nTile=nTile 0x5CB110,
            slot.pTileSet=this 0x5CB116, slot.nRefCount=1
            0x5CB11D, eax=i 0x5CB137, tile->m_nVRamTile=i
            0x5CB139} and the next loop-top test exits (Ghidra:
            bVar3 = true; if (bVar3) break;).  0ac5cbf42 misread
            this as run-to-completion ("last free slot wins") and
            made ours mark every free slot; those stray slots are
            ones DetachFromVRam never empties, so teardown crashed
            on stale pTileSet pointers (test 574 SIGSEGV in
            ClearAll) -- reverted 07258f212 (not UB either way,
            pure control flow).
  tail:     0x5CB147 reload tile, `and byte [tile+0x70], 0xFD`
            (0x5CB150, m_nVRamFlags bit 1 cleared -- BOTH exits of
            the free arm); eax==-1 (no free slot) -> 0x5CB179 return
            the pre-zeroed return slot (0); else 0x5CB159 reload
            defs[vramTile].nRefCount -> return (1 when found).

Ours keeps AssociateTile out-of-line (real call, `NOTE: Inlined.`
marker) -- the call-stream compare only counts stub hits, so the
inlining asymmetry compares EQUAL (c5caf50 EmptyTile rule) and the
def/tile stores land in identically-addressed blocks.

Fixture, per set (c5caf50 pattern): CInfTileSet this (m_pVRamPool/
m_pResTiles/m_nTiles via exe literals 0xB0/0xB4/0xB8 orig, LIVE ours),
a CVRamPool blob (m_nVTiles +0, m_pTileDefs +8), an 8-entry
TileDefinition array (stride 12), a CResInfTile tile blob (sizeof
0x72 static_assert; fake vptr at 0, m_nVRamTile/m_nVRamFlags LIVE),
and the m_pResTiles pointer array.  Occupied defs carry nTile=40+i,
nRefCount=2, pTileSet=0x1BADB002 (data, identical both sides); free
defs carry {-1, 0, 0}.  No stubs: every touched code path is real on
one side and inlined on the other.

Returns 'u32': -1 guards, 0 not-found, 1 found, refcount when
attached -- full eax both sides.
"""

CASE = {
    'name': 'CInfTileSet::AttachToVRam',
    'short': 'AttachToVRam pool association',
    'exe': 0x5CB090,
    'ours': 'CInfTileSet::AttachToVRam',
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
OCC_PTSET = 0x1BADB002   # occupied defs' pTileSet (nonzero fixture data)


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
        # defs content: free slots {-1,0,0}, occupied {40+i,2,OCC_PTSET}
        free = set(inp['free'])
        for i in range(POOL_TILES):
            if i in free:
                m.uc.mem_write(defs + 12 * i + d_ntile, p('<iii', -1, 0, 0))
            else:
                m.uc.mem_write(defs + 12 * i + d_ntile,
                               p('<iii', 40 + i, 2, OCC_PTSET))
        # attached set: the def the tile points at mirrors a live
        # association {nTile=arg, nRefCount=2, pTileSet=this}
        if inp['vram'] >= 0:
            m.uc.mem_write(defs + 12 * inp['vram'] + d_ntile,
                           p('<iii', inp['arg'], 2, this))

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
    # pool NULL -> eax=-1 (0x5CB09B)
    'A-pool-null': dict(poolnull=True, ntiles=1, arg=0, vram=-1, free=[]),
    # nTile < 0 -> eax=-1 (0x5CB0AB)
    'B-arg-negative': dict(ntiles=1, arg=-3, vram=-1, free=[0]),
    # nTile == m_nTiles -> eax=-1 (0x5CB0B3 upper bound)
    'C-arg-oob': dict(ntiles=4, arg=4, vram=-1, free=[0]),
    # m_pResTiles[nTile] NULL -> eax=-1 (0x5CB0C5)
    'D-tile-null': dict(ntiles=1, arg=0, vram=-1, free=[0], tilenull=True),
    # attached: def[4] refcount 2 -> ++ -> return 3, flags untouched
    'E-attached': dict(ntiles=1, arg=0, vram=4, free=[]),
    # one free slot (index 5) among 8 -> returns 5, tile vram 5,
    # def[5]={0,1,this}, flags bit 1 cleared
    'F-single-free': dict(ntiles=1, arg=0, vram=-1, free=[5]),
    # THE FINDING: three free slots (1,3,6) -> the found-flag break
    # (0x5CB103 loop-top test / 0x5CB12F flag set) stops the loop after
    # the FIRST: only def[1] gets {0,1,this} and tile vram becomes 1.
    # A no-break body marks all three and leaves tile vram 6 -- the
    # 0ac5cbf42 regression this set pins (emu kept writes 5 vs 13)
    'G-multi-free-first-wins': dict(ntiles=1, arg=0, vram=-1,
                                    free=[1, 3, 6]),
    # no free slot -> tile vram stays -1, no def stores, flags still
    # cleared, return 0 (pre-zeroed return slot, 0x5CB179)
    'H-no-free': dict(ntiles=1, arg=0, vram=-1, free=[]),
    # m_nVTiles == 0 -> loop body never runs -> return 0 (0x5CB0F8)
    'I-pool-empty': dict(ntiles=1, arg=0, vram=-1, free=[], nvt=0),
}
