"""Shared G3-AREA fixtures: a live CGameArea for emu cases (g2 convention).

g2 owns the chitin -> CInfGame seam; g3 adds the half the G3 rows share
(docs/survey-emu-needstate.md "G3-AREA"): a CGameArea blob whose object/
sprite CPtrList heads hold planted MFC-ordered walk nodes, the
search-grid width/height words, and the m_pGame seed with the GAME_SHIFT
fold.  The time-stop/chitin gate globals stay in g2.plant_g2 -- pass its
(game_pad, arrobj) return straight into plant_area().

Everything is planted on BOTH sides at each side's real offsets: exe
CGameArea offsets are frozen listing literals (evidence 46D140.md /
46D590.md / 70F800.md), ours offsets come only from layout.our_offsets /
layout.nested_offset on the build's PDB -- never literals (fix 2).

The area blob belongs to the caller: blk_alloc'd as `this` for CGameArea
methods (c46d140) or as a separate blob planted through m_pArea
(c70f800).  Its size must cover each side's plants -- plant_area asserts
loudly against area_sz (exe needs 0x9AE + LIST_SZ; ours' live layout
asserts against the same budget).  Walk nodes are the caller's too:
alloc_nodes() through the build's blk_alloc gives inp-INDEPENDENT
addresses in the BLK region (journaled if a row ever writes them --
'other'-region nodes would silence a real divergence).

MFC CPtrList shape (the order GetAllInRange/GetAllInPoly rely on):
list block +0 vptr, +4 head, +8 tail, +0xc count, +0x10 m_pNodeFree;
nodes 0xC bytes {+0 next, +4 prev, +8 id}, NULL-terminated forward chain
in insertion order.  plant_area() writes vptr 0 (no virtuals driven by
the current rows) and the real head/tail/count triple.
"""

import struct

# exe CGameArea literals, listing-verified (46D140.md / 46D590.md /
# 70F800.md; 0x46d140/0x46d590/0x70f99a)
EXE_PGAME = 0x234          # m_pGame -> CInfGame*
EXE_VERTSORT = 0x992       # m_lVertSort; MFC head pointer at +4 (0x996)
EXE_VERTSORTB = 0x9AE      # m_lVertSortBack; head at +4 (0x9B2)
EXE_SEARCH = 0x76C         # m_search CSearchBitmap subobject
EXE_WH = 0x852             # search-grid width/height words (8 bytes)
EXE_VIS_BASE = 0x860       # m_visibility CVisibilityMap subobject (0x46bad0)
EXE_VIS_WIDTH = 0x866      # CVisibilityMap::m_nWidth (SHORT, vis+6)
EXE_VIS_HEIGHT = 0x868     # CVisibilityMap::m_nHeight (SHORT, vis+8)

# exe CPtrList / node geometry
LIST_SZ = 0x18
NODE_SZ = 0xC
NODE_MAX = 4               # alloc_nodes() count: inp-independent addresses

# exe minimum area extent the plants above need (0x9AE + LIST_SZ, slack)
AREA_SZ = 0xA00

# MFC AddTail free-list pool: the exe's real AddTail (0x7FBE4E, NewNode
# 0x7FB2C4) pops [list+0x10]; ours' bump_new operator-new stub hands out
# the same F_k = heap bump base + FREE_STRIDE*(k) (c46d140 rule).  F0 is
# machine.py's heap-bump start, so this is only valid while NO other
# operator-new fired before the AddTails (assert in the case if unsure).
FREE_F0 = 0x11001000
FREE_STRIDE = 16


def area_offsets(side, pdb=None):
    """Per-side CGameArea offsets.

    {'pgame', 'front', 'back', 'search', 'wh'}; front/back are the MFC
    HEAD offsets (member base + 4).  ours reads m_GridSquareDimensions
    through m_search live (tuple-or-scalar, c70f800 rule).
    """
    if side == 'orig':
        return {'pgame': EXE_PGAME,
                'front': EXE_VERTSORT + 4,
                'back': EXE_VERTSORTB + 4,
                'search': EXE_SEARCH,
                'wh': EXE_WH,
                'vis': EXE_VIS_BASE,
                'visw': EXE_VIS_WIDTH,
                'vish': EXE_VIS_HEIGHT}
    import layout
    ao = layout.our_offsets(pdb, 'CGameArea')
    vo = layout.our_offsets(pdb, 'CVisibilityMap')
    vis = ao['m_visibility'][0]
    gsd = layout.nested_offset(pdb, 'CSearchBitmap',
                               ('m_GridSquareDimensions',))
    return {'pgame': ao['m_pGame'][0],
            'front': ao['m_lVertSort'][0] + 4,
            'back': ao['m_lVertSortBack'][0] + 4,
            'search': ao['m_search'][0],
            'wh': ao['m_search'][0]
                  + (gsd[0] if isinstance(gsd, tuple) else gsd),
            'vis': vis,
            'visw': vis + vo['m_nWidth'][0],
            'vish': vis + vo['m_nHeight'][0]}


def alloc_nodes(alloc):
    """NODE_MAX walk nodes via the caller's allocator (blk_alloc in
    build(): shared order on both sides -> identical addresses)."""
    return [alloc(NODE_SZ) for _ in range(NODE_MAX)]


def _chain(m, nodes, ids):
    """Write a NULL-terminated MFC node chain of EXACTLY len(ids) nodes;
    returns (head, tail).  Unused pool nodes are left as planted
    (plant_freelist owns their links)."""
    n = len(ids)
    assert n <= NODE_MAX, len(ids)
    prev = 0
    for i in range(n):
        nxt = nodes[i + 1] if i + 1 < n else 0
        m.uc.mem_write(nodes[i], struct.pack('<IIi', nxt, prev, ids[i]))
        prev = nodes[i]
    return (nodes[0] if n else 0, nodes[n - 1] if n else 0)


def plant_area(m, side, area, inp, offs, area_sz=AREA_SZ, game=0,
               game_pad=0, nodes=None):
    """Fill an allocated CGameArea blob on `side`.

    offs      area_offsets(side, pdb) -- per-side member offsets
    inp       front/back: walk-node id lists (default []); width/height:
              search-grid dims (default 0/0)
    game      the CGameArea owner's blob address, planted into m_pGame
              (exe stores it verbatim; see game_pad)
    game_pad  g2.plant_g2's fold: exe m_pGame = game, ours = game + pad,
              so ours' real array/grid reads land on the exe's absolute
              addresses (orig side gets pad 0 from plant_g2 itself)
    nodes     alloc_nodes() blocks -- required once front/back non-empty

    Every plant asserts against area_sz so PDB drift fails loudly at
    build time, never as an in-emulation fault.
    """
    def wr(off, data):
        assert off >= 0 and off + len(data) <= area_sz, hex(area + off)
        m.uc.mem_write(area + off, data)

    wr(offs['wh'], struct.pack('<ii', inp.get('width', 0),
                               inp.get('height', 0)))
    wr(offs['visw'], struct.pack('<h', inp.get('visw', 0)))
    wr(offs['vish'], struct.pack('<h', inp.get('vish', 0)))
    wr(offs['pgame'], struct.pack('<I', (game + game_pad) & 0xFFFFFFFF))
    for key in ('front', 'back'):
        ids = inp.get(key) or []
        if ids:
            assert nodes is not None and len(nodes) >= NODE_MAX, key
        head, tail = _chain(m, nodes or [], ids)
        # CPtrList header at (head offset - 4): vptr, head, tail, count
        wr(offs[key] - 4, struct.pack('<IIII', 0, head, tail, len(ids)))
    return area


def plant_freelist(m, list_addr, n):
    """Plant the MFC free pool for `n` upcoming AddTail allocations into
    the list block at `list_addr` (its +0x10 m_pNodeFree pops NewNode).
    Chain EXACTLY n entries so both sides finish m_pNodeFree == 0 --
    NewNode reads [F_k] BEFORE the caller overwrites node+0 (c46d140).
    """
    assert n <= NODE_MAX, n
    for k in range(n):
        nxt = FREE_F0 + FREE_STRIDE * (k + 1) if k + 1 < n else 0
        m.uc.mem_write(FREE_F0 + FREE_STRIDE * k, struct.pack('<I', nxt))
    if n:
        m.uc.mem_write(list_addr + 0x10, struct.pack('<I', FREE_F0))
