# Emulator case for CInfinity::AttachVRamRect (orig 0x5CCE90).
#
# BOOL CInfinity::AttachVRamRect(int x1, int y1, int x2, int y2)
#   clamps the rect to nTilesX/nTilesY, then detaches every tile of the OLD
#   rVRamRect that lies outside the new rect and attaches every tile of the
#   new rect that lies outside the old one, then stores the new rect.
#
# Fixture: CInfinity receiver (nTilesX=2, nTilesY=2) plus a planted CResWED
# world: WED_TILEDATA blobs per cell, WED_LAYERHEADER blobs, tile-list WORD
# arrays and five fake CInfTileSet receivers.  All getters are stubbed:
#   GetTileData(nLayer, x, y) / GetTileList(nLayer) / GetLayerHeader(nLayer)
# with per-set scripted rets (the call order is deterministic, so a wrong
# sequence exhausts the script -> 0 = visible fixture bug, not a pass).
# AttachToVRam/DetachFromVRam are recorded with ret 0; their tile-index arg
# (and the CInfTileSet receiver) is the observable -- ours must drive the
# exact same attach/detach sequence with the same indices.
#
# exe side call sites (iwd2.exe, imagebase 0x400000):
#   0x4011c0 ILT -> CResWED::GetTileData      (thiscall, 3 stack args)
#   0x4012e0 ILT -> CResWED::GetTileList      (thiscall, 1 stack arg)
#   0x401190 ILT -> CResWED::GetLayerHeader   (thiscall, 1 stack arg)
#   0x5CB190     CInfTileSet::DetachFromVRam  (thiscall, 1 stack arg)
#   0x5CB090     CInfTileSet::AttachToVRam    (thiscall, 1 stack arg)

import struct

CASE = {
    'name': 'CInfinity::AttachVRamRect',
    'short': 'AttachVRamRect clamps, detaches old-rect-only tiles, attaches new-rect-only tiles',
    'exe': 0x5CCE90,
    'ours': ('map', '?AttachVRamRect@CInfinity@@QAEHHHHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'pResWED', 'nTilesX', 'nTilesY', 'rVRamRect'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'gtd_orig': 0x4011C0,
        'gtd_ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z'),
        'gtl_orig': 0x4012E0,
        'gtl_ours': ('map', '?GetTileList@CResWED@@QAEPAGI@Z'),
        'glh_orig': 0x401190,
        'glh_ours': ('map', '?GetLayerHeader@CResWED@@QAEPAUWED_LayerHeader_st@@I@Z'),
        'det_orig': 0x5CB190,
        'det_ours': ('map', '?DetachFromVRam@CInfTileSet@@QAEHH@Z'),
        'att_orig': 0x5CB090,
        'att_ours': ('map', '?AttachToVRam@CInfTileSet@@QAEHH@Z'),
    },
}

# WED_TILEDATA fields per cell key:
#   (nStartingTile, nNumTiles, nSecondary, bFlags, bAnimSpeed, wFlags)
# tile list TL: 32 WORDs, TL[10]=17 TL[11]=18 TL[20]=20; TL2: [30].
_TL = [0] * 32
_TL[10] = 17
_TL[11] = 18
_TL[20] = 20

SETS = {
    # old rVRamRect empty (left<0) -> no detach pass; 2x2 attach sweep:
    #   (0,0) secondary-tile path  (wFlags&2, nSecondary=5)  -> Attach(5)
    #   (1,0) multi-tile list path -> Attach(17), Attach(18)
    #   (0,1) bFlags&1 primary skip + bFlags&4 -> layer 2 -> Attach(30)
    #   (1,1) GetTileData NULL -> nothing
    'no-old-rect-attach': {
        'ntx': 2, 'nty': 2, 'old': (-1, 0, 0, 0),
        'x1': 0, 'y1': 0, 'x2': 1, 'y2': 1,
        'tds': {
            'A': (10, 2, 5, 0, 0, 2),
            'B': (10, 2, -1, 0, 0, 0),
            'C': (20, 1, -1, 5, 0, 0),
            'D': (0, 1, -1, 0, 0, 0),
        },
        'lhs': {'L2': (1, 1)},
        'tls': {'TL': _TL, 'TL2': [30]},
        'gtd': ['A', 'B', 'C', 'D', None],
        'gtl': ['TL', 'TL', 'TL2'],
        'glh': ['L2'],
    },
    # old rect {0,0,0,1} vs new (1,1,1,1): detach (0,0)+(0,1), attach (1,1).
    'old-rect-detach': {
        'ntx': 2, 'nty': 2, 'old': (0, 0, 0, 1),
        'x1': 1, 'y1': 1, 'x2': 1, 'y2': 1,
        'tds': {
            'A': (10, 2, 5, 0, 0, 2),      # detached via secondary
            'B': (10, 2, -1, 0, 0, 0),     # detached via list 17,18
            'E': (20, 1, -1, 0, 0, 0),     # attached via list TL[20]=20
        },
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['A', 'B', 'E'],
        'gtl': ['TL', 'TL', 'TL'],
        'glh': [],
    },
    # args (-5,100,3,-2) clamp to (0,1,1,0): empty attach range (y1>y2),
    # detach still sweeps all 4 old cells; covers nNumTiles=0 and bFlags&1
    # (no list call, no layer call) guard paths.
    'clamp-empty-attach': {
        'ntx': 2, 'nty': 2, 'old': (0, 0, 1, 1),
        'x1': -5, 'y1': 100, 'x2': 3, 'y2': -2,
        'tds': {
            'A': (10, 2, 5, 0, 0, 2),
            'F': (0, 0, -1, 0, 0, 0),      # nNumTiles=0 -> no detach calls
            'G': (0, 1, -1, 1, 0, 0),      # bFlags&1, no layer -> nothing
        },
        'lhs': {},
        'tls': {'TL': _TL},
        'gtd': ['A', None, 'F', 'G'],
        'gtl': ['TL', 'TL'],
        'glh': [],
    },
    # guard paths: GetLayerHeader NULL (bFlags&8 -> layer 3) and
    # GetTileList NULL (primary path), old rect empty so no detach pass.
    'null-guards': {
        'ntx': 2, 'nty': 2, 'old': (-1, 0, 0, 0),
        'x1': 0, 'y1': 0, 'x2': 1, 'y2': 0,
        'tds': {
            'H': (0, 1, -1, 9, 0, 0),      # bFlags 0x1|0x8 -> layer 3, header NULL
            'I': (0, 1, -1, 0, 0, 0),      # GetTileList NULL -> nothing
        },
        'lhs': {},
        'tls': {},
        'gtd': ['H', 'I'],
        'gtl': [None],
        'glh': [None],
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [
        ('x1', blk_alloc(4), 4, 'val'),
        ('y1', blk_alloc(4), 4, 'val'),
        ('x2', blk_alloc(4), 4, 'val'),
        ('y2', blk_alloc(4), 4, 'val'),
    ])
    for name in ('x1', 'y1', 'x2', 'y2'):
        m.set_arg(name, 0, p('<I', inp[name] & 0xFFFFFFFF))

    # CInfinity members
    wed = blk_alloc(0x40)
    ts = [blk_alloc(0x10) for _ in range(5)]
    m.uc.mem_write(inf + off['pTileSets'], b''.join(p('<I', t) for t in ts))
    m.uc.mem_write(inf + off['pResWED'], p('<I', wed))
    m.uc.mem_write(inf + off['nTilesX'], p('<i', inp['ntx']))
    m.uc.mem_write(inf + off['nTilesY'], p('<i', inp['nty']))
    m.uc.mem_write(inf + off['rVRamRect'], p('<4i', *inp['old']))

    # WED world blobs (identical addresses both sides: single-plant)
    tds = {}
    for key, fields in inp['tds'].items():
        b = blk_alloc(0x10)
        tds[key] = b
        # WED_TILEDATA: nStartingTile@0, nNumTiles@2, nSecondary@4 (SHORT),
        # bFlags@6, bAnimSpeed@7, wFlags@8 — exe tests byte [td+6]&1 and
        # word [td+8] against the 0x84EC0A mask (5cd135 / 5cd151).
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
    m.add_stub({'name': 'CInfTileSet::DetachFromVRam', 'addr': addrs['det_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfTileSet::AttachToVRam', 'addr': addrs['att_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m
