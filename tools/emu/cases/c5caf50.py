"""0x5CAF50 CInfTileSet::~CInfTileSet -- differential emu case.

exe: thiscall, void (epilogue `add esp,0x10` then plain `ret` -- no
stack args to pop).  Shape (all addresses from the exe listing):

  0x5CAF6E  eax=[this+0xB4] (m_pResTiles); NULL -> tail 0x5CB069
  0x5CAF82  eax=[this+0xB8] (m_nTiles); jle -> free path 0x5CB059
  loop 0x5CAF94: pTile=m_pResTiles[i]; NULL slot -> sleep check
    0x5CAFA5-0x5CAFEF  CVRamPool::EmptyTile INLINED:
        vramTile=[pTile+0x64]; negative or >= [m_pVRamPool+0x0]
        (m_nVTiles) -> skip;  defs=[pool+0x8]; d=&defs[12*vramTile];
        d->pTileSet (d+0x8) != 0 -> [pTileSet+0xB4][d->nTile*4]
        (m_pResTiles[nTile])->m_nVRamTile ([+0x64]) = -1 (0x5CAFD4);
        else 0x5CAFDB-0x5CAFEF: d->nTile=-1, d->nRefCount=0,
        d->pTileSet=0
    0x5CAFF3-0x5CB010  g_pChitin [0x8CF6D8] +0x542 -> CDimm::Dump
        0x785C10 (pTile, 1, 0) thiscall
    0x5CB01E  vcall [[pTile]+4] (scalar deleting dtor, flag 1)
        -> m_pResTiles[i]=0
    0x5CB02E  i%700==699 -> SleepEx(60, 0) through IAT [0x84733C]
  0x5CB059  free(m_pResTiles) via 0x7E9689 (caller `add esp,4` ->
        cdecl semantics), then
  0x5CB069  tail: [this+0xB8]=0 (m_nTiles=0) and CVidTile dtor
        0x7B1700 on this+8 (empty body, always called), SEH unwind.

Ours (src/CInfinity.cpp:170-190) is the same shape EXCEPT the
compiler kept CVRamPool::EmptyTile ("NOTE: Uninline.") out-of-line as
?EmptyTile@CVRamPool@@QAEHH@Z -- and that body
(src/CInfinity.cpp:937-949) matches the exe's inlined 0x5CAFA5-0x5CAFEF
guard-for-guard, store-for-store (nVTile<0 || >= m_nVTiles skip;
pTileSet path stores -1 into m_pResTiles[nTile]->m_nVRamTile; then
nTile=-1, pTileSet=NULL, nRefCount=0).  So EmptyTile is deliberately
NOT stubbed on ours: the real body runs and its writes into the
planted pool/defs/tile blocks are compared through the write lane
(identical blk addresses both sides) -- exactly the state-compare the
call-lane asymmetry needs (RenderBlack real-CRect::IsRectEmpty rule).

Everything else is called on both sides and stubbed/compared under one
name: CDimm::Dump (this = chitin+CDimm offset, which drifts -- exe
literal 0x542 vs ours' LIVE PDB offset -- so the receiver is masked;
args pRes/1/0 compare, pRes is the planted tile block on both sides),
SleepEx (exe IAT 0x84733C vs ours' own ?SleepEx@@YAIIH@Z code symbol,
c4297c0 pattern), free (exe helper 0x7E9689 vs ours' UCRT import slot
via pe.import_slots(), 'free' action so no real heap is touched), the
scalar deleting dtor vcall [[pTile]+4] (planted fake vtable, kind
'iat' at fake_vt+4, c435040 pattern; args this=pTile, flag=1 compare),
and the empty CVidTile dtor -- the exe calls 0x7B1700 while ours'
equally empty dtor is inlined to nothing (CVidTile has no virtuals,
so no vptr writes either way): recorded on the exe side, excluded from
the comparison (inline_ok, c5cb630 IsRectEmpty rule).

Fixtures, per set: a CInfTileSet this (this_size 0xC0, seeded via exe
literals 0xB0/0xB4/0xB8 orig, layout LIVE ours), a CVRamPool blob
(m_nVTiles at +0, m_pTileDefs at +8), a TileDefinition array (stride
12: nTile 0, nRefCount 4, pTileSet 8), a CResInfTile tile blob
(sizeof 0x72, static_assert in src/CInfinity.h; vptr at 0 planted to
the fake vtable, m_nVRamTile at exe +0x64 / ours LIVE), a chitin blob
for g_pChitin (exe global 0x8CF6D8 vs ours' ?g_pChitin@@3PAVCChitin@@A,
c5cb630 pattern), and the m_pResTiles pointer array.  All blob
addresses are identical on both sides (deterministic blk_alloc).
No ours-side address or offset literals anywhere: ours' offsets come
from layout.our_offsets, ours' call targets from the map / import
table.

Sets: NULL-array tail; zero and negative m_nTiles (free path with no
loop); happy tile (full chain: EmptyTile -1 store into the tile via
the self-referencing pTileSet->m_pResTiles[nTile] chain + definition
zeroing + Dump + deleting-dtor vcall + slot NULL + free + m_nTiles=0);
all-NULL slots (loop runs, nothing fires); vramTile<0 and
vramTile>=m_nVTiles (EmptyTile skipped but Dump/delete still fire and
the definition stays untouched -- pins the skip bounds);
pTileSet==0 (the else branch zeroes nTile/nRefCount/pTileSet and does
NOT store -1 anywhere); and the 700-tile set with only slot 699 live
(pins the i%700==699 SleepEx arm exactly once, after 699 empty
iterations).
"""


CASE = {
    'name': 'CInfTileSet::~CInfTileSet',
    'short': 'InfTileSet::dtor',
    'exe': 0x5CAF50,
    'ours': ('map', '??1CInfTileSet@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'sleep_iat': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'free_orig': 0x7E9689,
        'cvdtor_orig': 0x7B1700,
    },
}

# Ours locks the pool of video memory tiles (VRamPoolGuard); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

# CResInfTile blob size: src/CInfinity.h static_assert sizeof == 0x72
# (exe-side CResInfTile::m_nVRamTile at +0x64; ours LIVE in build()).
TILE_SIZE = 0x72


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(4 * max(inp['ntiles'], 1))
    pool = blk_alloc(0x10)
    defs = blk_alloc(12 * 8)     # 8 TileDefinitions, vramTile space
    tile = blk_alloc(TILE_SIZE)
    fake_vt = blk_alloc(0x10)
    chitin = blk_alloc(0x600)    # spans CDimm at exe +0x542 / ours' cDimm
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])              # dtor: no stack args

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_pool, off_arr, off_n = 0xB0, 0xB4, 0xB8
        off_cdim, off_vram = 0x542, 0x64
        d_nvt, d_defs = 0x0, 0x8
        d_ntile, d_nref, d_ptset = 0x0, 0x4, 0x8
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ts = layout.our_offsets(pdb, 'CInfTileSet')
        off_pool = ts['m_pVRamPool'][0]
        off_arr = ts['m_pResTiles'][0]
        off_n = ts['m_nTiles'][0]
        off_cdim = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        off_vram = layout.our_offsets(pdb, 'CResInfTile')['m_nVRamTile'][0]
        po = layout.our_offsets(pdb, 'CVRamPool')
        d_nvt, d_defs = po['m_nVTiles'][0], po['m_pTileDefs'][0]
        td = layout.our_offsets(pdb, 'TileDefinition')
        d_ntile = td['nTile'][0]
        d_nref = td['nRefCount'][0]
        d_ptset = td['pTileSet'][0]

    # CInfTileSet fields: NULL array (set A) or the planted array + count
    if not inp['arrnull']:
        m.uc.mem_write(this + off_arr, p('<I', arr))
    m.uc.mem_write(this + off_n, p('<i', inp['ntiles']))
    m.uc.mem_write(this + off_pool, p('<I', pool))
    # CVRamPool blob: 8 tiles, defs array
    m.uc.mem_write(pool + d_nvt, p('<i', 8))
    m.uc.mem_write(pool + d_defs, p('<I', defs))
    # the live tile: fake vtable ptr at +0, seeded m_nVRamTile
    m.uc.mem_write(tile + 0, p('<I', fake_vt))
    m.uc.mem_write(tile + off_vram, p('<i', inp['vram']))
    # the live slot's TileDefinition; ptset='this' self-references the
    # tileset so EmptyTile's chain m_pResTiles[nTile]->m_nVRamTile=-1
    # lands on the tile itself (nTile == live index)
    di = inp['idx'] if inp['idx'] is not None else 0
    ptset = this if inp['ptset'] == 'this' else 0
    m.uc.mem_write(defs + 12 * di + d_ntile, p('<i', inp['ntile']))
    m.uc.mem_write(defs + 12 * di + d_nref, p('<i', inp['nref']))
    m.uc.mem_write(defs + 12 * di + d_ptset, p('<I', ptset))
    # m_pResTiles[idx] = the tile (or a NULL slot)
    if inp['idx'] is not None:
        m.uc.mem_write(arr + 4 * inp['idx'], p('<I', tile))
    # g_pChitin -> the planted chitin blob
    m.uc.mem_write(addrs['gpc_' + side], p('<I', chitin))

    # CDimm::Dump(pRes, 1, 0): direct call both sides; receiver =
    # chitin+CDimm offset which drifts per side -> masked; pRes/1/0
    # compare (pRes = the planted tile block on both sides).
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # SleepEx(60, 0): exe through the IAT slot, ours through its own
    # platform symbol (c4297c0); same name -> compared.  Only the 699
    # set hits it.
    if side == 'orig':
        m.add_stub({'name': 'SleepEx', 'kind': 'iat',
                    'addr': addrs['sleep_iat'], 'conv': 'stdcall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'SleepEx', 'kind': 'code',
                    'addr': addrs['sleep_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0}})
    # free(m_pResTiles): exe helper 0x7E9689 (caller cleans with
    # `add esp,4` at 0x5CB060 -> cdecl semantics), ours through its
    # UCRT import slot; 'free' action records the pointer, no real
    # heap is touched on either side.
    if side == 'orig':
        m.add_stub({'name': 'free', 'kind': 'code',
                    'addr': addrs['free_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    else:
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': pe.import_slots()['free'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    # scalar deleting dtor vcall [[pTile]+4]: planted fake vtable, kind
    # 'iat' writes the hook magic into the slot (c435040 pattern);
    # recorded both sides (this=pTile, flag=1 compare).
    m.add_stub({'name': 'CResInfTile::scalar deleting dtor', 'kind': 'iat',
                'addr': fake_vt + 4, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # empty CVidTile dtor at this+8: exe calls its 0x7B1700, ours'
    # equally empty dtor is inlined away (no virtuals -> no vptr
    # writes either way) -> recorded exe-side, excluded (inline_ok,
    # c5cb630 IsRectEmpty rule).
    if side == 'orig':
        m.add_stub({'name': 'CVidTile::~CVidTile', 'kind': 'code',
                    'addr': addrs['cvdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    # CVRamPool::EmptyTile: ours runs its REAL out-of-line body (not
    # stubbed); the exe inlined it -- the pool/defs/tile writes land in
    # identically-addressed blocks and are compared via the write lane.
    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    # m_pResTiles NULL -> tail: m_nTiles=0 + CVidTile dtor, nothing else
    'A-null-array': dict(ntiles=0, arrnull=True, idx=None,
                         vram=0, ntile=0, nref=0, ptset=0),
    # m_nTiles == 0 -> straight to free(m_pResTiles)
    'B-zero-tiles': dict(ntiles=0, arrnull=False, idx=None,
                         vram=0, ntile=0, nref=0, ptset=0),
    # m_nTiles < 0 -> same free path (jle)
    'C-negative-tiles': dict(ntiles=-3, arrnull=False, idx=None,
                             vram=0, ntile=0, nref=0, ptset=0),
    # happy tile: EmptyTile full chain (self-referencing pTileSet:
    # tile->m_nVRamTile 5 -> -1, def nTile -1 / nRefCount 0 / pTileSet
    # 0) + Dump + deleting dtor + slot NULLed + free + m_nTiles=0
    'D-happy': dict(ntiles=1, arrnull=False, idx=0,
                    vram=5, ntile=0, nref=1, ptset='this'),
    # two NULL slots: loop runs twice, nothing fires, free still runs
    'E-null-slots': dict(ntiles=2, arrnull=False, idx=None,
                         vram=0, ntile=0, nref=0, ptset=0),
    # vramTile < 0: EmptyTile skipped (def stays nref=1/ptset=this --
    # pins the lower bound), Dump + delete still fire
    'F-vram-negative': dict(ntiles=1, arrnull=False, idx=0,
                            vram=-1, ntile=0, nref=1, ptset='this'),
    # vramTile == m_nVTiles (8): EmptyTile skipped (upper bound)
    'G-vram-oob': dict(ntiles=1, arrnull=False, idx=0,
                       vram=8, ntile=0, nref=1, ptset='this'),
    # pTileSet == 0: else branch zeroes nTile/nRefCount/pTileSet and
    # stores NO -1 (tile vram stays 5)
    'H-ptset-null': dict(ntiles=1, arrnull=False, idx=0,
                         vram=5, ntile=3, nref=2, ptset=0),
    # 700 tiles, only slot 699 live: pins i%700==699 -> SleepEx(60,0)
    # exactly once, after 699 empty iterations
    'I-sleep-699': dict(ntiles=700, arrnull=False, idx=699,
                        vram=-1, ntile=0, nref=0, ptset=0),
}
