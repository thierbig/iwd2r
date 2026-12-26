"""0x59B260 CGameRemoteObjectArray::Delete(LONG localObjectID) -> BOOL,
differential emu.

All-bucket unlink walk, 152 bytes: for every bucket slot walk the
chain, and on entry->localObjectID == arg unlink the node -- head
branch rewrites m_pArray[bucket] = entry->pNext (the compared write),
mid branch rewrites prev->pNext = entry->pNext (a compared write into
the 0xC field of the PREVIOUS node) -- then operator delete the node
and resume from the successor.  The head flag is NOT reset after a
head delete, so two consecutive matching nodes both take the head
branch (pinned by 'del-two-head-matches').  Always returns TRUE.

Fixture (per side, deterministic blk order): this 8 bytes (m_pArray
at +0, m_nArraySize at +4 -- exe frozen, ours from the build PDB via
layout), an 8-slot bucket pointer array, five 0x10 list entries.
One stub per side: operator delete (exe cdecl 0x7FC984, ours sized
??3@YAXPAXI@Z -- the recorded arg lists differ in length by ABI, so
inline_ok with a 'free' action on both sides; the free EVENT count
and order are compared, the stack pops are caller-side cdecl).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::Delete',
    'short': 'Delete(LONG localObjectID) -> BOOL',
    'exe': 0x59B260,
    'ours': ('map', '?Delete@CGameRemoteObjectArray@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'sdel_orig': 0x7FC984,
        'sdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        arr_off = cg['m_pArray'][0]
        size_off = cg['m_nArraySize'][0]
    else:
        arr_off, size_off = 0, 4

    this = blk_alloc(8)
    buck = blk_alloc(4 * 8)     # bucket pointer array (8 slots)
    e0 = blk_alloc(0x10)
    e1 = blk_alloc(0x10)
    e2 = blk_alloc(0x10)
    e3 = blk_alloc(0x10)
    e4 = blk_alloc(0x10)
    cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('loid', cell, 4, 'val')])
    m.uc.mem_write(this + arr_off, pack('<I', buck))
    m.uc.mem_write(this + size_off, pack('<H', inp['size']))
    m.uc.mem_write(cell, pack('<I', inp['loid']))

    m.add_stub({'name': 'sdel_' + side, 'kind': 'code',
                'addr': addrs['sdel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'action': 'free', 'default': {}})

    # plant a chain: (bucket, [entry blobs in order], [loids])
    def entry(a, loid, nxt):
        m.uc.mem_write(a, pack('<IIII', 0x00010001, 0x00020001,
                               loid, nxt))

    def head(bucket, first):
        m.uc.mem_write(buck + bucket * 4, pack('<I', first))

    topo = inp['topo']
    if topo == 'hs':                    # single head node matches
        head(0, e0)
        entry(e0, 5, 0)
    elif topo == 'mt':                  # head 6 stays, tail 5 unlinks mid
        head(1, e1)
        entry(e1, 6, e2)
        entry(e2, 5, 0)
    elif topo == 'hc':                  # head matches, successor stays
        head(2, e2)
        entry(e2, 5, e3)
        entry(e3, 7, 0)
    elif topo == 'th':                  # BOTH nodes match: two head
        head(1, e1)                     # branches (head flag not reset)
        entry(e1, 5, e2)
        entry(e2, 5, 0)
    elif topo == 'm3':                  # middle of three unlinks via
        head(1, e1)                     # prev->pNext = successor
        entry(e1, 6, e2)
        entry(e2, 5, e3)
        entry(e3, 7, 0)
    elif topo == 'nm':                  # no match anywhere
        head(0, e0)
        entry(e0, 6, 0)
    elif topo == 'mb':                  # matches in two buckets
        head(0, e0)
        entry(e0, 5, 0)
        head(2, e3)
        entry(e3, 5, 0)
    # topo 'none': every bucket NULL
    return m


W = dict(loid=5, size=3, topo='hs')

SETS = {
    # single-node bucket: head branch rewrites the bucket slot to NULL
    'del-head-single': dict(W),
    # tail of a 2-chain matches: mid branch, prev->pNext = NULL
    'del-mid-two': dict(W, topo='mt'),
    # head of a 2-chain matches: bucket slot now points at successor
    'del-head-chain': dict(W, topo='hc'),
    # both nodes match: head branch twice, both freed, bucket NULL
    'del-two-head-matches': dict(W, topo='th'),
    # middle of three: prev->pNext = third node, walk continues
    'del-mid-of-three': dict(W, topo='m3'),
    # no node matches: nothing freed, no writes, TRUE
    'del-nomatch': dict(W, topo='nm'),
    # matches in bucket 0 and bucket 2: full outer loop runs
    'del-multi-bucket': dict(W, topo='mb'),
    # every bucket NULL: outer loop skips, TRUE
    'del-empty': dict(W, topo='none'),
    # m_nArraySize 0: immediate TRUE before any bucket read
    'del-size-zero': dict(W, topo='none', size=0),
}
