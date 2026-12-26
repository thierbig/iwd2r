"""0x40E080 CAIResponse::InList(SHORT) -- linear OfType search.

Exe (40e080-listing): head = [this+0xC] (embedded list's m_pNodeHead);
NULL -> al=0 ret 4.  Otherwise walks the 12-byte nodes (next@0, prev@4,
value@8): per node `mov eax,[node+8]` (CAIAction*), next = [node],
`push actionID; mov ecx,eax; call CAIAction::OfType 0x403BC0` (compares the
action's id WORD [ecx] against the pushed WORD, sete al) -- hit -> al=1,
exhausted -> al=0.  The arg is read as a full dword at [esp+0xC] but the
callee consumes only its low WORD.

Ours (src/CAIResponse.cpp:85): GetHeadPosition/GetNext over the same list
(compat inline) and `action->OfType(actionID)` -- ours compiles the walk
inline the same way and calls ours' OfType out-of-line or inlines it; both
sides run their REAL OfType (no stub, no seeded return), so the verdict
rides the compared nodes, return value and `this` bytes.

Fixture: the CAIAction blobs are mapped blk-arena blocks with the id WORD
at +0 (OfType only reads [ecx]); the 12-byte list nodes are blk-arena
'other'-lane blocks wired next/prev/value exactly as Choose's case plants
them; the CAIResponse header carries the 0x24-byte shape with an empty
vptr (never dereferenced by InList) and the list header at +8.

Sets cover: empty list ret 0 (no OfType call), single-node hit ret 1,
two-node miss-then-hit ret 1 (drives the continue edge), two-node
all-miss ret 0, id 0xFFFF (SHORT -1; word compare keeps the high dword
irrelevant), and a node whose id matches but whose successor is NULL
(last-node hit).
"""

import struct

CASE = {
    'name': 'CAIResponse::InList(SHORT)',
    'short': 'CAIResponse::InList',
    'exe': 0x40E080,
    'ours': ('map', 'CAIResponse::InList'),
    'convention': 'thiscall',
    'returns': 'u8',
    'this_class': 'CAIResponse',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # CAIAction blobs: id WORD at +0 (OfType reads [ecx] only)
    ids = inp['ids']
    acts = []
    for aid in ids:
        a = blk_alloc(8)
        m.uc.mem_write(a, struct.pack('<HH', aid & 0xFFFF, 0))
        acts.append(a)

    # 12-byte nodes: next@0, prev@4, value@8 (VC6 CPtrList node shape)
    nodes = [blk_alloc(12) for _ in acts]
    for i, act in enumerate(acts):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, act))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    # obj vptr, 4 SHORTs (2 dwords), then the 7-dword list header:
    # vptr@+8, head@+0xC, tail@+0x10, count@+0x14, free@+0x18,
    # blocks@+0x1C, nBlockSize@+0x20 (exe reads head at [ecx+0xC])
    m.uc.mem_write(this, struct.pack('<9I', 0, 0, 0,
                                     head, tail, len(nodes), 0, 0, 10))
    # re-snapshot: the planted list IS the initial state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    # empty list: head NULL -> FALSE without touching any node
    'empty-list': dict(ids=[], arg=0x1F),
    # single node hit: 0x2A == 0x2A
    'single-hit': dict(ids=[0x2A], arg=0x2A),
    # miss then hit: drives the loop-continue edge
    'miss-then-hit': dict(ids=[0x1, 0x2B], arg=0x2B),
    # all miss: full walk -> FALSE
    'all-miss': dict(ids=[0x1, 0x2], arg=0x3),
    # SHORT -1 boundary: word compare, high dword ignored
    'id-minus-one': dict(ids=[0xFFFF, 0x2], arg=0xFFFF),
    # last-node hit with NULL successor
    'last-node-hit': dict(ids=[0x5, 0x6], arg=0x6),
}
