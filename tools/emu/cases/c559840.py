"""0x559840 CWorldMap::GetAllLinks(DWORD nMap, DWORD nArea) ->
CWorldMapList* (listing /tmp/task204/a559840.txt).

exe shape (thiscall ret 8): new CWorldMapList (op_new 0x7fc95b, 0x1c
bytes, ctor inlined), then four walks N -> S -> W -> E over
m_ppAreas[nMap][nArea]'s edge (start,count) pairs, AddTail per link.
The image differs in HOW it appends -- north/west pull from the MFC
node pool inline (carve via CPlex::Create 0x7fb7a8 when freeHead==0,
chain, pull), south/east call CList::NewNode 0x547800 (which carves
through the same CPlex::Create).  NewNode and ConstructElements run
REAL on the exe side: machine.py records calls only for stub/watch
addresses, so the differing callee shape is invisible to the calls
lane by design; the compared payload is the final node bytes and the
list linkage in the heap lane.

DELIBERATE COMPAT DEVIATION, NOT COMPARED: the exe's MFC CList header
is 0x1c bytes (vptr, pHead@4, pTail@8, count@0xc, freeHead@0x10,
plex@0x14, blockSize@0x18) with a CPlex block-pool allocator, while
ours (compat/mfc_list.h, comment at its line 296) is 0x14 bytes
(m_nBlockSize@0x10) with plain new.  The list header lives in the blk
'other' region: it is not replayed into final_state, and its
asymmetric header stores only demote the write-sequence compare, so
the verdict floor here is EQUAL(state).  What IS compared: every node
(pNext/pPrev/data) and the tail-linkage writes into previously pulled
nodes, in the heap lane.

Node pool: preseed_heap(10 * 0xC) preseeded with the post-carve chain
(node_i.pNext = node_{i+1}) IDENTICALLY on both sides -- the exe's
carve re-writes those same bytes, so carved and never-carved runs
agree, and unpulled nodes match too.  The CPlex stub hands back b1-4
so the caller's `add eax,4` lands on the pool.  Sets stay at <= 5
links, so exactly one CPlex call happens per run (either shape), and
pull order is always node0, node1, ... -- ours' op_new stub returns
the same sequence (header, then nodes in AddTail order).  No stub ret
drives control flow; every branch is driven by inputs (wrap-skip
flips the unsigned `nLink < nLinkStart + nLinkCount` guard past 2^32;
row/area sets flip the m_ppAreas indexing arms).

CWorldMapArea edge offsets are exe constants; ours' live PDB offsets
are asserted equal to them (seam check, not a pin), stride 0xF0.
"""

import struct
from pathlib import Path

EXE_PPAREAS = 0x14           # mov eax,[edi+0x14] (m_ppAreas)
AREA_STRIDE = 0xF0           # CWorldMapArea stride (exe lea chain)
NODE_STRIDE = 0xC            # CNode: pNext, pPrev, data (4)
POOL_NODES = 10              # exe list header blockSize = 0xA

# exe CWorldMapArea edge-field offsets (verified vs the listing and
# FileFormat.h)
EDGE_OFF = {
    'n': (0x50, 0x54),   # m_nNorthEdgeStartingLink / m_nNorthEdgeCount
    'w': (0x58, 0x5C),   # m_nWestEdgeStartingLink / m_nWestEdgeCount
    's': (0x60, 0x64),   # m_nSouthEdgeStartingLink / m_nSouthEdgeCount
    'e': (0x68, 0x6C),   # m_nEastEdgeStartingLink / m_nEastEdgeCount
}
EDGE_NAME = {
    'n': ('m_nNorthEdgeStartingLink', 'm_nNorthEdgeCount'),
    'w': ('m_nWestEdgeStartingLink', 'm_nWestEdgeCount'),
    's': ('m_nSouthEdgeStartingLink', 'm_nSouthEdgeCount'),
    'e': ('m_nEastEdgeStartingLink', 'm_nEastEdgeCount'),
}

EXE = {'new': 0x7FC95B, 'plex': 0x7FB7A8}
OURS = {'new': ('map', '??2@YAPAXI@Z')}

CASE = {
    'name': 'CWorldMap::GetAllLinks',
    'short': 'CWorldMap::GetAllLinks',
    'exe': 0x559840,
    'ours': ('map', '?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_ppAreas',),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    # fixed allocation order both sides -> identical raw addresses;
    # row1[0]/row1[1] swap the two area slots so every (nmap,narea)
    # combo reads a different address than nmap=0 would
    this = blk_alloc(size)
    pp = blk_alloc(8)                 # m_ppAreas[2]
    row0 = blk_alloc(8)
    row1 = blk_alloc(8)
    areas = blk_alloc(AREA_STRIDE * 2)
    lst = blk_alloc(0x20)             # the returned CList header
    nmap_b = blk_alloc(4)
    narea_b = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nmap', nmap_b, 4, 'val'), ('narea', narea_b, 4, 'val')])

    # node pool, preseeded with the post-carve chain identically both
    # sides (heap lane is state-compared as a whole)
    b1 = m.preseed_heap(NODE_STRIDE * POOL_NODES,
                        bytes(NODE_STRIDE * POOL_NODES), 0)
    m.uc.mem_write(b1, b''.join(
        struct.pack('<III', b1 + NODE_STRIDE * (i + 1)
                    if i < POOL_NODES - 1 else 0, 0, 0)
        for i in range(POOL_NODES)))

    off = ctx['off'][side]
    assert off['m_ppAreas'] == EXE_PPAREAS, off
    m.set_this(EXE_PPAREAS, struct.pack('<I', pp))
    m.uc.mem_write(pp, struct.pack('<II', row0, row1))
    m.uc.mem_write(row0, struct.pack('<II', areas, areas + AREA_STRIDE))
    m.uc.mem_write(row1, struct.pack('<II', areas + AREA_STRIDE, areas))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ao = layout.our_offsets(pdb, 'CWorldMapArea')  # (offset, size) vals
        for k, (so, co) in EDGE_OFF.items():
            assert ao[EDGE_NAME[k][0]][0] == so, (k, EDGE_NAME[k][0], ao)
            assert ao[EDGE_NAME[k][1]][0] == co, (k, EDGE_NAME[k][1], ao)

    # plant both areas' edge fields (exe offsets == ours, asserted)
    for ai in (0, 1):
        a = inp.get('a%d' % ai, {})
        base = areas + AREA_STRIDE * ai
        for k, (so, co) in EDGE_OFF.items():
            start, count = a.get(k, (0, 0))
            m.uc.mem_write(base + so,
                           struct.pack('<II', start & 0xFFFFFFFF, count))

    if side == 'orig':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'rets': [lst], 'inline_ok': True})
        # CPlex::Create(pHead, nMax, cbElement), callee-pops 0xC; returns
        # b1-4 so the caller's add eax,4 lands on the pool
        m.add_stub({'name': 'CPlex::Create', 'kind': 'code',
                    'addr': addrs['plex_orig'], 'conv': 'stdcall',
                    'nargs': 3, 'pop': 0xC, 'rets': [b1 - 4],
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'rets': [lst] + [b1 + NODE_STRIDE * i
                                     for i in range(POOL_NODES)],
                    'inline_ok': True})
    m.set_arg('nmap', 0, struct.pack('<I', inp['nmap']))
    m.set_arg('narea', 0, struct.pack('<I', inp['narea']))
    return m


SETS = {
    # 4 links; west is the empty-edge skip arm
    'base': dict(nmap=0, narea=0,
                 a0=dict(n=(10, 2), s=(20, 1), w=(30, 0), e=(40, 1)),
                 a1=dict()),
    # only the inline carve/pull shape (north) allocates
    'north-inline': dict(nmap=0, narea=0,
                         a0=dict(n=(0, 3)), a1=dict()),
    # NewNode-call shape (south) + its head arm (oldTail==0: north is
    # empty, so the south pull is the first tail insert)
    'south-newnode': dict(nmap=0, narea=0,
                          a0=dict(n=(9, 0), s=(11, 2), w=(13, 1), e=(0, 1)),
                          a1=dict()),
    'high-values': dict(nmap=0, narea=0,
                        a0=dict(n=(0x80000000, 1), s=(0xFFFFFFF0, 1),
                                w=(0, 1), e=(7, 1)),
                        a1=dict()),
    # start+count wraps past 2^32 -> unsigned guard skips the arm
    'wrap-skip': dict(nmap=0, narea=0,
                      a0=dict(n=(0xFFFFFFFE, 3), s=(5, 1), w=(6, 1),
                              e=(8, 1)),
                      a1=dict()),
    # second row pointer arm: row1[0] -> the SECOND area slot
    'row1': dict(nmap=1, narea=0, a0=dict(), a1=dict(n=(100, 2))),
    # second area arm via row0[1]
    'area1': dict(nmap=0, narea=1, a0=dict(), a1=dict(n=(55, 1))),
    # row1[1] swaps back to the first area slot
    'both': dict(nmap=1, narea=1,
                 a0=dict(n=(21, 1), s=(22, 1), w=(23, 1), e=(24, 1)),
                 a1=dict()),
}
