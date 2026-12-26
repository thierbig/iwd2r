"""0x40AA00 CAIIdList::Find(this, LONG id) -> CAIId*.

Exe body 0x40AA00..0x40AA3C: reads m_faster (this+0x34) once; the faster
arm checks (id < m_nArray this+0x3C) && (0 < id) and indexes m_pIdArray
(this+0x38)[id] -- note the bounds test order and the strict id > 0; the
walk arm follows the CPtrList head (m_idList+4 -> this+0x1C) through
nodes {next@0, prev@4, data@8} comparing node->data->m_id (CAIId
{m_id@0, m_line CString@4}) and returns the first match or NULL.  Ours
(src/CAIIdList.cpp Find(LONG)) compiles to the same two arms; both sides
run their real list/array code with no stubs -- nothing here calls out of
the compiled function bodies.

Fixture: the faster sets plant a deterministic node block per non-NULL
array slot (same blk_alloc order both sides -> same addresses); the walk
sets build the same hand-made node chain c40a790 used (head planted at
m_idList+4 on each side's own layout through ctx['off']).  Sets cover the
array hit, every bounds edge (id == 0, id == m_nArray, negative id), the
walk hit on the first/second node, walk no-match, and the empty walk
list.  Expected verdict EQUAL on every set (no own-image values are
stored).
"""

import struct

CASE = {
    'name': 'CAIIdList::Find',
    'short': 'CAIIdList::Find(id)',
    'exe': 0x40AA00,
    'ours': ('map', '?Find@CAIIdList@@QBEPAVCAIId@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_idList', 'm_faster', 'm_pIdArray', 'm_nArray'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO            # same fixture addresses both sides

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id', blk_alloc(4), 4, 'val')])
    m.set_arg('id', 0, struct.pack('<i', inp['id']))

    off = ctx['off'][side]
    m.set_this(off['m_faster'], struct.pack('<I', inp['faster']))
    if inp['faster']:
        n = inp['narray']
        arr = blk_alloc(max(n, 1) * 4)
        nodes = []
        for i, slot in enumerate(inp['slots']):
            if slot is None:
                nodes.append(None)
            else:
                node = blk_alloc(0x10)
                nodes.append(node)
        m.set_this(off['m_pIdArray'], struct.pack('<I', arr))
        m.set_this(off['m_nArray'], struct.pack('<i', n))
        for i, node in enumerate(nodes):
            if node is not None:
                m.uc.mem_write(arr + 4 * i, struct.pack('<I', node))
    else:
        nodes, caiids = [], []
        for _ in inp['ids']:
            nodes.append(blk_alloc(0x10))
            caiids.append(blk_alloc(0x10))
        for i, nid in enumerate(inp['ids']):
            # CAIId { m_id@0, m_line CString@4 (untouched here) }
            m.uc.mem_write(caiids[i], struct.pack('<i', nid))
            # list node {next@0, prev@4, data@8}
            m.uc.mem_write(nodes[i], struct.pack('<III',
                nodes[i + 1] if i + 1 < len(nodes) else 0, 0, caiids[i]))
        m.set_this(off['m_idList'] + 4,
                   struct.pack('<I', nodes[0] if nodes else 0))
    return m


def _faster(narray, slots, hit, nid):
    return dict(faster=1, narray=narray, slots=tuple(slots), hit=hit, id=nid)


def _walk(ids, id):
    return dict(faster=0, ids=tuple(ids), id=id)


SETS = {
    # faster arm, slot 2 hit
    's01-faster-hit': _faster(4, (None, None, 'n', None), 2, 2),
    # faster arm, id == 0 -> NULL (strict 0 < id)
    's02-faster-id0': _faster(4, (None, 'n', None, None), 1, 0),
    # faster arm, id == m_nArray -> NULL (strict id < nArray)
    's03-faster-oob': _faster(4, (None, 'n', None, None), 1, 4),
    # faster arm, negative id -> NULL
    's04-faster-negative': _faster(4, (None, 'n', None, None), 1, -7),
    # faster arm, NULL slot inside bounds -> NULL
    's05-faster-null-slot': _faster(4, (None, None, 'n', None), 2, 1),
    # walk arm, first node matches
    's06-walk-first': _walk((100, 200), 100),
    # walk arm, second node matches (first m_id differs)
    's07-walk-second': _walk((100, 200), 200),
    # walk arm, no match -> walks the whole chain -> NULL
    's08-walk-no-match': _walk((100, 200, 300), 999),
    # walk arm, empty list -> NULL
    's09-walk-empty': _walk((), 100),
    # walk arm, negative ids on the nodes, negative search id hits
    's10-walk-negative': _walk((-5, 3), -5),
}
