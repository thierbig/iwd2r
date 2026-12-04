"""0x7D9120 yfSectionSizeManager::Add(song, section, start, size, offset)
-- insert `start..start+size-1` into the song-section-size list, deleting
or truncating every overlapped node and splitting the straddling one.

Evidence docs/evidence/7D9120.md (read-only, #190 N3-D); exe listing
/tmp/t4b5/7d9120-annot.txt, verified instruction-by-instruction.  Shape:
`this` is the 8-byte manager (vptr +0, sectionsizes +4 -- never a vcall
here); nodes are 0x18 bytes {song +0, section +4, start +8, size +0xc,
startoffset +0x10, next +0x14}, identical layout on both images.  Arms,
all driven below:
  empty-list early return (exe 0x7d912f je): operator_new 0x18 at
    0x7fc95b, next=NULL first ([eax+0x14]), then the five fields, ret.
  main walk (head 0x7d9192): branch1 = curr->start > start || currEnd <
    newEnd (jg 0x7d9328 / jl 0x7d9324) with the truncate-head sub-arm
    (0x7d933f), truncate-tail sub-arm (0x7d937d) and the size==0 unlink
    (prev!=NULL 0x7d939a / head 0x7d93ae); exact-match delete
    (0x7d91b6..0x7d91c0, unlink 0x7d91cb/0x7d91e2); branch3 = else, with
    truncate-head 0x7d92df, truncate-tail 0x7d930c and the split arm
    0x7d920d (new node inserted before curr, curr shifted forward).
  tail (0x7d9286): operator_new 0x18 FIRST, then the insert walk
    (break when newEnd < curr->start: insert-before 0x7d93c0/0x7d93d3;
    end of list: prev->next 0x7d93e3).  THE #190 N3-D ARM: when the walk
    emptied the list (esi==0 at 0x7d92b0) the exe jumps to 0x7d93f6 and
    DELETES the freshly built node (operator_delete 0x7fc984 at
    0x7d940a) -- it allocates it and throws it away.  Ours is the
    KEEP-branch `delete newSectionSize`; the sets truncate-head-zero and
    exact-match-size0 drive exactly this state and prove the two agree
    (two operator_delete calls, sectionsizes stays NULL).  The exe's
    prev==NULL-with-nonempty-list path (0x7d93df je -> the 0x7d93fd
    walk-to-tail loop) is unreachable: the loop always runs once when
    sectionsizes!=NULL, so ecx(prev) is set -- dead code on both sides.

Stubbed: operator new (exe 0x7FC95B / ours ??2@YAPAXI@Z, cdecl nargs 1,
'bump_new' -- the pushed size 0x18 is itself compared) and operator
delete (exe 0x7FC984 / ours ??3@YAXPAX@Z, cdecl nargs 1, 'free').  No
other callee exists on either side.  Pre-existing list nodes are planted
on the blk arena; every per-run operator_new bumps from HEAP_BUMP0 in a
fresh Machine, so node addresses match side for side and the recorded
writes compare directly.

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
writes are the manager's +4 head and every touched node's fields, and
the call streams (bump_new 0x18 / free per node) compare exactly.

Precedents: c49d8a0 (bump_new/free stub contract), c405e00 (planted
linked list, per-side field offsets), c4f5b10 (getter shape).
"""

import struct

CASE = {
    'name': 'yfSectionSizeManager::Add',
    'short': 'yfSectionSizeManager::Add',
    'exe': 0x7D9120,
    'ours': 'yfSectionSizeManager::Add',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}

NODE = 0x18
HEAD = 4                    # sectionsizes at this+4


def node_fields(song, section, start, size, off, nxt):
    return struct.pack('<5iI', song, section, start, size, off, nxt)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    song, section, start, size, off = inp['args']
    this = blk_alloc(8)
    nodes = [blk_alloc(NODE) for _ in inp['nodes']]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('song', blk_alloc(4), 4, 'val'),
                 ('section', blk_alloc(4), 4, 'val'),
                 ('start', blk_alloc(4), 4, 'val'),
                 ('size', blk_alloc(4), 4, 'val'),
                 ('offset', blk_alloc(4), 4, 'val')])
    for i, (nm, _a, _s, _md) in enumerate(m.arg_blocks):
        m.set_arg(nm, 0, struct.pack('<i', (song, section, start, size, off)[i]))

    # Planted list: song/section go through as distinct per-node noise so
    # the split arm's copies are visible in the trace; chain order is the
    # planted order.
    chain = nodes[1:] + [None]
    for i, (n, nxt) in enumerate(zip(nodes, chain)):
        s, sz, o = inp['nodes'][i]
        m.uc.mem_write(n, node_fields(0x100 + i, i, s, sz, o, nxt or 0))
    m.uc.mem_write(this + HEAD, struct.pack('<I', nodes[0] if nodes else 0))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})

    return m


def nd(start, size, off):
    return (start, size, off)


W = dict(args=(7, 2, 100, 50, 11), nodes=[])

SETS = {
    # sectionsizes==NULL: the empty-list early-return arm (one bump_new,
    # next stored NULL first, five fields, no walk).
    'first-add-empty': dict(W),
    # Same arm at the edges: song 0, section -1, start 0, size 1,
    # offset negative.
    'first-add-edges': dict(W, args=(0, -1, 0, 1, -5)),
    # newEnd(9) < curr->start(200): branch1 with no truncation, tail
    # walk breaks at the first node -> insert BEFORE it (sectionsizes
    # head store).
    'insert-before-head': dict(W, args=(9, 9, 0, 10, 0),
                               nodes=[nd(200, 10, 1)]),
    # currEnd(9) < newEnd(59): branch1 no-op, tail walk runs to NULL ->
    # prev->next append.
    'append-after-tail': dict(W, nodes=[nd(0, 10, 4)]),
    # start(0) <= curr->start(10), newEnd(29) < currEnd(109): branch3
    # truncate-head (0x7d92df): curr becomes (30, 80, off+20), new node
    # inserted before it.
    'branch3-truncate-head': dict(W, args=(3, 3, 0, 30, 9),
                                  nodes=[nd(10, 100, 5)]),
    # branch1 truncate-head (0x7d933f) consuming the whole node
    # (v2 = 30-20... curr->size 30-30 == 0) then the size==0 unlink
    # (head arm 0x7d93ae) AND the #190 N3-D tail: the freshly allocated
    # tail node is deleted (0x7d940a) because sectionsizes ended NULL.
    # Two frees, list stays empty -- the KEEP-branch comparison.
    'truncate-head-zero': dict(W, args=(1, 1, 0, 50, 8),
                               nodes=[nd(20, 30, 3)]),
    # branch1 truncate-tail (0x7d937d): currEnd(29) in [10,49] ->
    # curr->size = 10; tail appends after it.
    'truncate-tail': dict(W, args=(4, 4, 10, 40, 6), nodes=[nd(0, 30, 2)]),
    # branch3 truncate-tail (0x7d930c) needs newEnd == currEnd exactly:
    # add 8..14 over node 5..14 -> curr->size = 3, then append.
    'branch3-truncate-tail': dict(W, args=(0, 0, 8, 7, 1),
                                  nodes=[nd(5, 10, 1)]),
    # exact match on the SECOND node: branch1 no-ops on n1, exact-match
    # unlink via prev->next (0x7d91cb), tail appends after n1.
    'exact-match-delete-mid': dict(W, nodes=[nd(0, 10, 1), nd(50, 10, 2)]),
    # exact match on the HEAD node: unlink via the sectionsizes store
    # (0x7d91e2), list ends empty -> tail node deleted (N3-D arm again,
    # through the other unlink site).
    'exact-match-delete-head': dict(W, args=(0, 0, 5, 5, 0),
                                    nodes=[nd(5, 5, 7)]),
    # split arm (0x7d920d), prev==NULL: 8..11 splits node 5..14 into
    # (5,3,off1) + (12,10,off=8+4-5); new node lands between them.
    'split-arm-head': dict(W, args=(7, 2, 8, 4, 0), nodes=[nd(5, 10, 1)]),
    # split arm with prev!=NULL: n1 no-ops (branch1), n2 splits.
    'split-arm-mid': dict(W, nodes=[nd(0, 1, 8), nd(5, 10, 1)]),
    # one add grazing three nodes: n1/n3 branch1 no-ops, n2 branch3
    # no-op, tail inserts before n3 with prev!=NULL -- the mixed-pass
    # shape.
    'multi-node-graze': dict(W, nodes=[nd(0, 10, 1), nd(20, 10, 2),
                                       nd(40, 10, 3)]),
    # negative coordinates: branch3 truncate-tail with newEnd==currEnd
    # in the negatives (-15 > -20 -> size = 5), then append.
    'negative-range': dict(W, args=(1, 1, -15, 5, 0), nodes=[nd(-20, 10, 4)]),
    # boundary: size-0 add (newEnd == start-1) exactly matches a size-0
    # node -> exact-match delete of the only node -> tail node deleted
    # (N3-D arm, third entry path).
    'exact-match-size0': dict(W, args=(0, 0, 0, 0, 0), nodes=[nd(0, 0, 9)]),
}
