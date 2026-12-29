"""differential emu case: CInfinity::RequestTile (0x5D0AD0).

Spec from the exe listing (0x5d0ad0..0x5d0e8a, verified instruction-by-
instruction) against ours' ?RequestTile@CInfinity@@QAEXHHEH@Z
(src/CInfinity.cpp).

void CInfinity::RequestTile(int x, int y, unsigned char a3, int priority)
  requests area tile (x, y): a3 bit0 = request the tile(s) directly,
  bit1 = request their dual-tile partners instead, bit2 = "layer" mode
  (v1 = 4) which requests only dual tiles during the layer walk.

Flow: v1 = (a3 & 4) ? 4 : 1, a3 &= 3; GetTileData(0,x,y)
NULL -> return; if !(bFlags & 1): GetTileList(0), then the secondary gate
(wFlags & [0x84EC0A] mask, nSecondary != -1): taken and
0 <= nSecondary < m_nTiles requests pTileSets[0]->m_pResTiles[nSecondary];
gate FAILED (mask 0 or -1) the loop walks nNumTiles entries of pTileList
from nStartingTile and requests each pTileSets[0]->m_pResTiles[nTile];
branch taken but nSecondary OOB jumps 0x5d0b5f/0x5d0b67 PAST the loop
straight to the layer walk.  Each primary tile: (bit0) SetPriority+Request
on the tile, (bit1) SetPriority+Request on m_pDualTileRes, (bit2) dead (a3
was masked to 3 -- the FIXME "will never be true" is faithful).  Then the
layer walk: bFlags & 0x1E picks nLayer (4->2, 8->3, 16->4, else 1),
GetLayerHeader(nLayer), and for every cell GetTileData(nLayer,x,y) /
GetTileList(nLayer) / requests pTileSets[**nLayer**]->m_pResTiles[nTile]
with the v1 triple (bit0 direct, bit2 dead, bit4 dual-only).
Finally, if the AREA tile's nSecondary != -1, the same bounded
SetPriority/Request pair runs once more against pTileSets[0] (5d0dfb..)
-- reachable ONLY when bFlags & 0x1E (0x5d0bdd exits before it
otherwise; 5d0cc8/5d0cdb skip into it on NULL header / zero height).

FINDING (fixed in src/CInfinity.cpp): the exe layer walk reads
pTileSets[nLayer] -- 0x5d0d3f `mov ecx, [esi + ebx*4]` with ebx = nLayer,
bounds against [ecx+0xB8] at 0x5d0d46, array [ecx+0xB4] at 0x5d0d4e --
while ours read pTileSets[0] there.  The primary walk (0x5d0b58
`mov ecx, [esi]`) and the final secondary block (0x5d0e1a) do use
pTileSets[0] on both sides.  The 'layer-walk' set below pins this: exe
requests Q2's dual from tile set 4, the old ours code found tile set 0's
m_nTiles = 3 and dropped nTile 2 (NULL entry) -> the DIFF was exactly the
SetPriority/Request records on D2.

Fixture: CInfinity receiver plus a planted CResWED world (WED_TILEDATA
blobs, WED_LAYERHEADER, tile-list WORD arrays) and fake CInfTileSets
(m_pResTiles/m_nTiles at exe +0xB4/+0xB8, ours via layout.our_offsets)
whose CResInfTile entries carry m_pDualTileRes at exe +0x6C (ours live).
All callees are stubbed; SetPriority/Request records (receiver + priority)
are the observable -- both sides must drive the exact same receivers in
the same order.  The getters are ret-scripted (deterministic order; a
wrong sequence exhausts the script -> 0 = visible fixture bug, not a pass).
The wFlags secondary mask [0x84EC0A] is CTiledObject::STATE_SECONDARY_TILE
(= 2) baked into each image's .data, so no planting is needed.

exe side call sites (iwd2.exe, imagebase 0x400000):
  0x4011c0 ILT -> CResWED::GetTileData      (thiscall, 3 stack args)
  0x4012e0 ILT -> CResWED::GetTileList      (thiscall, 1 stack arg)
  0x401190 ILT -> CResWED::GetLayerHeader   (thiscall, 1 stack arg)
  0x77e670     CRes::SetPriority(unsigned)  (thiscall, 1 stack arg)
  0x77e610     CRes::Request()              (thiscall, 0 stack args)"""

import struct

CASE = {
    'name': 'CInfinity::RequestTile',
    'short': 'RequestTile walks primary/secondary/layer tiles and drives CRes::SetPriority+Request',
    'exe': 0x5D0AD0,
    'ours': ('map', '?RequestTile@CInfinity@@QAEXHHEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'pResWED', 'nTilesX', 'nTilesY', 'rVRamRect'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gtd_orig': 0x4011C0,
        'gtd_ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z'),
        'gtl_orig': 0x4012E0,
        'gtl_ours': ('map', '?GetTileList@CResWED@@QAEPAGI@Z'),
        'glh_orig': 0x401190,
        'glh_ours': ('map', '?GetLayerHeader@CResWED@@QAEPAUWED_LayerHeader_st@@I@Z'),
        'sp_orig': 0x77E670,
        'sp_ours': ('map', '?SetPriority@CRes@@QAEXI@Z'),
        'rq_orig': 0x77E610,
        'rq_ours': ('map', '?Request@CRes@@QAEHXZ'),
    },
}

# WED_TILEDATA fields per cell key:
#   (nStartingTile, nNumTiles, nSecondary, bFlags, bAnimSpeed, wFlags)
_TL = [0] * 32
_TL[10] = 0
_TL[11] = 1
_TL2 = [0] * 32
_TL2[30] = 2

SETS = {
    # Primary multi-tile walk, a3 = 3: TL[10..12] -> tiles 0,1,2 of set 0;
    # tile 0 has dual D0 (bit1 fires), tile 1's dual is NULL, tile 2's
    # CResInfTile slot is NULL.  nSecondary = -1 -> no final block.
    # Expected: SP(R0,7) Req(R0) SP(D0,7) Req(D0) SP(R1,7) Req(R1).
    'happy-primary': {
        'x': 3, 'y': 4, 'a3': 3, 'priority': 7,
        'tds': {'P': (10, 3, -1, 0, 0, 0)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL'], 'glh': [],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {'R0': 'D0'},
    },
    # GetTileData(0,x,y) NULL -> immediate return, no calls at all.
    'null-td': {
        'x': 7, 'y': 8, 'a3': 3, 'priority': 7,
        'tds': {}, 'lhs': {}, 'tls': {},
        'gtd': [None], 'gtl': [], 'glh': [],
        'ntiles': {}, 'arr': {}, 'dual': {},
    },
    # bFlags & 1 set: primary block skipped entirely, no layer flags, no
    # secondary -> the function touches nothing but GetTileData.
    'bflags1-skip': {
        'x': 9, 'y': 10, 'a3': 3, 'priority': 7,
        'tds': {'P': (10, 3, -1, 1, 0, 0)},
        'lhs': {}, 'tls': {},
        'gtd': ['P'], 'gtl': [], 'glh': [],
        'ntiles': {}, 'arr': {}, 'dual': {},
    },
    # Secondary branch taken (wFlags & 2, nSecondary = 1 < 3): tile R1 gets
    # SetPriority+Request in the primary pass AND again in the final block
    # (nSecondary != -1) -> the same receiver twice.  R1's dual is NULL.
    # Expected: SP(R1,7) Req(R1) SP(R1,7) Req(R1).
    'secondary-path': {
        'x': 11, 'y': 12, 'a3': 3, 'priority': 7,
        'tds': {'P': (10, 1, 1, 0, 0, 2)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL', 'TL'], 'glh': [],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {},
    },
    # Secondary out of bounds (nSecondary = 5 >= m_nTiles): the bounds
    # fail jumps 0x5d0b67 straight to the bFlags & 0x1E region (0 here)
    # and exits -- NO loop runs (the nNumTiles loop is the ELSE arm of
    # the secondary gate, CInfinity.cpp NOTE 0x5D0B44).  Drives only
    # GetTileData + GetTileList; this set is the tripwire that ours
    # does NOT fall into the loop (a buggy ours would emit SP(R0,7)
    # Req(R0) SP(R1,7) Req(R1) and DIFF).
    'secondary-oob': {
        'x': 13, 'y': 14, 'a3': 1, 'priority': 7,
        'tds': {'P': (10, 2, 5, 0, 0, 2)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL', 'TL'], 'glh': [],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {},
    },
    # Layer walk: bFlags 0x10 -> nLayer 4; primary nNumTiles = 0; layer
    # header 2x1, cell (4,0,0) -> L0 -> TL2[30] = 2 -> tile 2 of TILE SET 4
    # (exe 0x5d0d3f), a3 = 4 -> v1 = 4 -> dual-only: SP(D2,9) Req(D2).
    # Tile set 0 holds R0/R1/NULL with m_nTiles = 3 (entry 2 is NULL), so
    # this set distinguishes WHICH tile set the layer walk reads.
    'layer-walk': {
        'x': 15, 'y': 16, 'a3': 4, 'priority': 9,
        'tds': {'P': (0, 0, -1, 0x10, 0, 0), 'L0': (30, 1, -1, 0, 0, 0)},
        'lhs': {'LH': (2, 1)},
        'tls': {'TL': _TL, 'TL2': _TL2},
        'gtd': ['P', 'L0', None], 'gtl': ['TL', 'TL2'], 'glh': ['LH'],
        'ntiles': {0: 3, 4: 5},
        'arr': {0: ['R0', 'R1', None], 4: ['Q0', 'Q1', 'Q2', 'Q3', 'Q4']},
        'dual': {'Q2': 'D2'},
    },
    # Layer walk with v1 = 1 (a3 = 3, bit2 clear): the direct arm
    # (5d0d5b v1&1) fires on the LAYER tile itself -- SP(Q2,9) Req(Q2)
    # on the tile, NOT on its dual D2 (v1&2 and v1&4 both 0), while
    # 'layer-walk' above drives only the dual via v1 = 4.
    'layer-direct': {
        'x': 15, 'y': 16, 'a3': 3, 'priority': 9,
        'tds': {'P': (0, 0, -1, 0x10, 0, 0), 'L0': (30, 1, -1, 0, 0, 0)},
        'lhs': {'LH': (2, 1)},
        'tls': {'TL': _TL, 'TL2': _TL2},
        'gtd': ['P', 'L0', None], 'gtl': ['TL', 'TL2'], 'glh': ['LH'],
        'ntiles': {0: 3, 4: 5},
        'arr': {0: ['R0', 'R1', None], 4: ['Q0', 'Q1', 'Q2', 'Q3', 'Q4']},
        'dual': {'Q2': 'D2'},
    },
    # Final secondary block (5d0dfb..) -- reached only when
    # bFlags & 0x1E (0x5d0bdd exits before it otherwise); here the
    # layer header is NULL (5d0cc8 -> 5d0dfb) so ONLY the final block
    # drives the area tile: primary loop first (nNumTiles 1, TL[10]=0
    # -> R0, a3 bit0), then nSecondary = 1 -> GetTileList(0) AGAIN
    # (5d0e06) -> R1 -> SP(R1,7) Req(R1) against pTileSets[0].
    # Expected: SP(R0,7) Req(R0) SP(R1,7) Req(R1).
    'final-block': {
        'x': 17, 'y': 18, 'a3': 1, 'priority': 7,
        'tds': {'P': (10, 1, 1, 0x10, 0, 0)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL', 'TL'], 'glh': [None],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {},
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [
        ('x', blk_alloc(4), 4, 'val'),
        ('y', blk_alloc(4), 4, 'val'),
        ('a3', blk_alloc(4), 4, 'val'),
        ('priority', blk_alloc(4), 4, 'val'),
    ])
    for name in ('x', 'y', 'a3', 'priority'):
        m.set_arg(name, 0, p('<I', inp[name] & 0xFFFFFFFF))

    # CInfinity members (pTileSets array of 5, pResWED pointer)
    wed = blk_alloc(0x40)
    ts = [blk_alloc(0xC0) for _ in range(5)]
    m.uc.mem_write(inf + off['pTileSets'], b''.join(p('<I', t) for t in ts))
    m.uc.mem_write(inf + off['pResWED'], p('<I', wed))

    # CInfTileSet { m_pResTiles, m_nTiles }: ours live from the PDB;
    # exe reads [ecx+0xB4]/[ecx+0xB8] (5d0b61/5d0b69, 5d0d46/5d0d4e).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        tso = layout.our_offsets(pdb, 'CInfTileSet')
        ro = layout.our_offsets(pdb, 'CResInfTile')
        ts_arr = tso['m_pResTiles'][0]
        ts_cnt = tso['m_nTiles'][0]
        res_dual = ro['m_pDualTileRes'][0]
        assert tso['m_pResTiles'][0] == 0xB4 and tso['m_nTiles'][0] == 0xB8
        assert ro['m_pDualTileRes'][0] == 0x6C
    else:
        ts_arr, ts_cnt, res_dual = 0xB4, 0xB8, 0x6C

    res = {}
    duals = {}
    for idx in sorted(inp['arr']):
        entries = inp['arr'][idx]
        ab = blk_alloc(max(0x10, 4 * len(entries)))
        addrs_out = []
        for key in entries:
            if key is None:
                addrs_out.append(0)
                continue
            if key not in res:
                res[key] = blk_alloc(0x80)
                dname = inp['dual'].get(key)
                if dname is not None and dname not in duals:
                    duals[dname] = blk_alloc(0x80)
                m.uc.mem_write(res[key] + res_dual,
                               p('<I', duals[dname] if dname else 0))
            addrs_out.append(res[key])
        m.uc.mem_write(ab, b''.join(p('<I', a) for a in addrs_out))
        m.uc.mem_write(ts[idx] + ts_arr, p('<I', ab))
        m.uc.mem_write(ts[idx] + ts_cnt, p('<i', inp['ntiles'].get(idx, 0)))

    # WED world blobs (identical addresses both sides: single-plant).
    # WED_TILEDATA: nStartingTile@0, nNumTiles@2, nSecondary@4 (SHORT),
    # bFlags@6, bAnimSpeed@7, wFlags@8 -- exe tests byte [td+6]&1
    # (5d0b1b) and word [td+8] against the 0x84EC0A mask (5d0b39).
    tds = {}
    for key, fields in inp['tds'].items():
        b = blk_alloc(0x10)
        tds[key] = b
        m.uc.mem_write(b, p('<HHhBBH', *fields))
    lhs = {}
    for key, (across, down) in inp['lhs'].items():
        b = blk_alloc(0x18)
        lhs[key] = b
        m.uc.mem_write(b, p('<2H14x', across, down))
    tls = {}
    for key, words in inp['tls'].items():
        b = blk_alloc(max(0x10, 2 * len(words)))
        tls[key] = b
        m.uc.mem_write(b, b''.join(p('<H', w) for w in words))

    def rets(seq, table):
        return [table.get(k, 0) if k else 0 for k in seq]

    m.add_stub({'name': 'CResWED::GetTileData', 'addr': addrs['gtd_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                'rets': rets(inp['gtd'], tds)})
    m.add_stub({'name': 'CResWED::GetTileList', 'addr': addrs['gtl_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'rets': rets(inp['gtl'], tls)})
    m.add_stub({'name': 'CResWED::GetLayerHeader', 'addr': addrs['glh_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'rets': rets(inp['glh'], lhs)})
    m.add_stub({'name': 'CRes::SetPriority', 'addr': addrs['sp_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Request', 'addr': addrs['rq_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m
