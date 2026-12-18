"""0x5152C0 CMessageGroup::CMessageGroup(const list<CMessage*>&, LONG, LONG).

    CMessage::CMessage(caller, target);          inlined in vanilla, out-of-line
                                                 in ours (ILT -> real base ctor;
                                                 unhooked both sides, no record)
    m_list is a std::list<CMessage*> sentinel head at this+0x10, size at
    this+0x14 (the list's second dword):
        sentinel = new(12); sentinel->_Next = _Prev = sentinel
        this->head = sentinel; this->size = 0
    (vanilla stores m_anAllocator[0] = (BYTE)caller BEFORE the alloc; ours after --
     compiler traffic, both land the same byte in m_anAllocator[0])
    then operator= semantics, hand-inlined (no operator= call on either side):
        self-assign guard: if (&src == this->head) return this
        loop A: while dst nodes remain, overwrite each value with src's
        loop B: extra dst nodes unlinked + deleted (size decrements)
        loop C: remaining src nodes appended as fresh new(12) nodes (size
                increments); the value dword is copied by vanilla's plain
                leaf 0x517000 (dst,src dword copy) -- ours inlines the same
                dword store.  Unhooked both sides; the value write is a
                plain heap write in both logs.
    returns this (EAX), __thiscall, ret 0xC.

Both sides read ONLY the src head pointer (vanilla at arg+4, ours at arg+0 --
each side never reads the other's slot) and never read the src size.  The
'messages' arg block is therefore seeded byte-identically with all three
dwords: [+0]=S, [+4]=S, [+8]=N (N = first src node or S when empty) where S
is the seeded src sentinel (self-linked, real heap) and the nodes chain
through _Next (+0) terminating back at S.  Whichever slot a side calls its
head, it finds S; the walk over seeded nodes uses _Next@0 and value@8, the
node shape BOTH codegen models use (each side's own fresh sentinel writes
[+0]=[+4]=self).

Node VALUES are arbitrary non-image constants -- the ctor never dereferences
the CMessage* values (no virtual calls), so no sub-objects are needed.

Allocations happen in identical order/sizes on both sides (dst sentinel,
then one 12-byte node per appended src node) so the bump heaps stay in
lockstep; 'bump_new' records synthetic zero dword writes per node and
'free' records nothing, so loop B's deletes compare clean.  operator
new/delete are the module-level ??2/??3 COMDATs (vanilla 0x7FC95B/0x7FC984);
ours reaches them through ILT thunks, which land on the same hooked address.

Verdict: write ORDER differs in four places (m_anAllocator[0] position, ours' extra
this+0x10/0x14 zero-init before the sentinel, final-vptr position, loop-C
copy/link interleaving) -- all compiler traffic, so the case sets
'field_mapped': True (order-insensitive EQUAL(state,layout)) and
'vptr_norm': True (the ctor vtable stores differ by image).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageGroup::CMessageGroup',
    'short': 'CMessageGroup::ctor',
    'exe': 0x5152C0,
    'ours': 'CMessageGroup::CMessageGroup',
    'convention': 'thiscall',
    'this_class': 'CMessageGroup',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_sourceId', 'm_anAllocator', 'm_messages'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    msgs = blk_alloc(12)             # src list head block: [+0]=S [+4]=S [+8]=N
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('messages', msgs, 12, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_sourceId'], struct.pack('<i', inp['caller']))

    # --- seed the src list: sentinel S self-linked at the blob start, then
    # one 12-byte node per value, _Next-chained (+0), last node's _Next back
    # to S; value dword at +8.  Identical byte image on both sides.
    node_sz = 12
    k = len(inp['values'])
    blob = m.preseed_heap(node_sz * (k + 1), b'', 0)
    saddr = blob

    def node(i):                     # i in 1..k: address of the i-th node
        return saddr + node_sz * i

    # sentinel: _Next = n1 (or self when empty), _Prev = self
    m.uc.mem_write(saddr, struct.pack(
        '<II', node(1) if k else saddr, saddr))
    for i in range(1, k + 1):
        nxt = node(i + 1) if i < k else saddr
        m.uc.mem_write(node(i), struct.pack('<II', nxt, saddr))
        m.uc.mem_write(node(i) + 8,
                       struct.pack('<I', inp['values'][i - 1]))

    # messages block: [+0]=S, [+4]=S, [+8]=N (both sides read their own slot)
    first = node(1) if k else saddr
    m.uc.mem_write(msgs, struct.pack('<III', saddr, saddr, first))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    # empty source: dst sentinel alloc only, loops A/B/C all fall through
    'set1-empty': dict(caller=0x11223344, target=0x55667788, values=[]),
    # one node: (BYTE)caller truncation lands 0x44 in m_anAllocator[0] on both sides
    'set2-one': dict(caller=0x11223344, target=-1, values=[0x11111111]),
    # two nodes, sign extremes in caller/target
    'set3-two': dict(caller=-0x40000000, target=0x3FFFFFFF,
                     values=[0x22222222, 0x33333333]),
    # four nodes exercises loop C's repeated new+link+size-increment cadence
    'set4-four': dict(caller=0x7F, target=0x8081,
                      values=[0x44444444, 0x55555555, 0x66666666, 0x77777777]),
}
