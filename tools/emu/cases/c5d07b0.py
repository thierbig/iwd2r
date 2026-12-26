# Emulator case for CInfinity::CancelRequestTile (orig 0x5D07B0).
#
# void CInfinity::CancelRequestTile(int x, int y, unsigned char a3)
#   the counterpart of RequestTile (0x5D0AD0, case c5d0ad0): the same walk
#   over the tile's own list or its secondary tile, then the layer walk, then
#   the secondary tile once more, with CRes::CancelRequest (0x77E370) on each
#   resource. Requests and cancels must pair up, or a tile scrolled out of
#   view stays requested and its memory is never given back.
#
# FINDINGS (fixed in src/CInfinity.cpp):
#   - the tile's own list is walked when the secondary tile is not shown
#     (0x5D082A/0x5D0834 -> 0x5D0895). Ours had the loop under the bounds
#     check of a shown secondary tile, so a plain tile was never cancelled:
#     'happy-primary';
#   - the layer walk uses pTileSets[nLayer] (0x5D09C8, bounds 0x5D09CF, array
#     0x5D09D7), not tile set 0: 'layer-walk';
#   - the last secondary block is only reached with bFlags & 0x1E (0x5D0912
#     je 0x5D0AC5): 'secondary-path'.
#
# The fixture is c5d0ad0's: a planted WED world and fake tile sets, all
# callees stubbed, and the CancelRequest receivers in order are compared.

import struct

CASE = {
    'name': 'CInfinity::CancelRequestTile',
    'short': 'CancelRequestTile walks primary/secondary/layer tiles and drives CRes::CancelRequest',
    'exe': 0x5D07B0,
    'ours': ('map', '?CancelRequestTile@CInfinity@@QAEXHHE@Z'),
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
        'rq_orig': 0x77E370,
        'rq_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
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
    # Expected: cancel R0, D0, R1.
    'happy-primary': {
        'x': 3, 'y': 4, 'a3': 3,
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
        'x': 7, 'y': 8, 'a3': 3,
        'tds': {}, 'lhs': {}, 'tls': {},
        'gtd': [None], 'gtl': [], 'glh': [],
        'ntiles': {}, 'arr': {}, 'dual': {},
    },
    # bFlags & 1 set: primary block skipped entirely, no layer flags, no
    # secondary -> the function touches nothing but GetTileData.
    'bflags1-skip': {
        'x': 9, 'y': 10, 'a3': 3,
        'tds': {'P': (10, 3, -1, 1, 0, 0)},
        'lhs': {}, 'tls': {},
        'gtd': ['P'], 'gtl': [], 'glh': [],
        'ntiles': {}, 'arr': {}, 'dual': {},
    },
    # Secondary branch taken (wFlags & 2, nSecondary = 1 < 3) and no layer
    # flags, so the last block is not reached. Expected: cancel R1 once.
    'secondary-path': {
        'x': 11, 'y': 12, 'a3': 3,
        'tds': {'P': (10, 1, 1, 0, 0, 2)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL', 'TL'], 'glh': [],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {},
    },
    # Secondary tile and a layer flag whose layer header is NULL: the last
    # block runs. Expected: cancel R1, D1, then R1, D1 again.
    'secondary-twice': {
        'x': 17, 'y': 18, 'a3': 3,
        'tds': {'P': (10, 1, 1, 2, 0, 2)},
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['P'], 'gtl': ['TL', 'TL'], 'glh': [None],
        'ntiles': {0: 3},
        'arr': {0: ['R0', 'R1', None]},
        'dual': {'R1': 'D1'},
    },
    # Secondary out of bounds (nSecondary = 5 >= m_nTiles): nothing is
    # cancelled, and the tile's own list is not walked instead.
    'secondary-oob': {
        'x': 13, 'y': 14, 'a3': 1,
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
    # (exe 0x5D09C8), a3 = 4 -> v1 = 4 -> the dual only. Expected: cancel D2.
    # Tile set 0 holds R0/R1/NULL with m_nTiles = 3 (entry 2 is NULL), so
    # this set distinguishes WHICH tile set the layer walk reads.
    'layer-walk': {
        'x': 15, 'y': 16, 'a3': 4,
        'tds': {'P': (0, 0, -1, 0x10, 0, 0), 'L0': (30, 1, -1, 0, 0, 0)},
        'lhs': {'LH': (2, 1)},
        'tls': {'TL': _TL, 'TL2': _TL2},
        'gtd': ['P', 'L0', None], 'gtl': ['TL', 'TL2'], 'glh': ['LH'],
        'ntiles': {0: 3, 4: 5},
        'arr': {0: ['R0', 'R1', None], 4: ['Q0', 'Q1', 'Q2', 'Q3', 'Q4']},
        'dual': {'Q2': 'D2'},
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
    ])
    for name in ('x', 'y', 'a3'):
        m.set_arg(name, 0, p('<I', inp[name] & 0xFFFFFFFF))

    # CInfinity members (pTileSets array of 5, pResWED pointer)
    wed = blk_alloc(0x40)
    ts = [blk_alloc(0xC0) for _ in range(5)]
    m.uc.mem_write(inf + off['pTileSets'], b''.join(p('<I', t) for t in ts))
    m.uc.mem_write(inf + off['pResWED'], p('<I', wed))

    # CInfTileSet { m_pResTiles, m_nTiles }: ours live from the PDB;
    # exe reads [ecx+0xB4]/[ecx+0xB8] (5d0844/5d0850, 5d09cf/5d09d7).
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
    # (5d07fd) and word [td+8] against the 0x84EC0A mask (5d0826).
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
    m.add_stub({'name': 'CRes::CancelRequest', 'addr': addrs['rq_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m
