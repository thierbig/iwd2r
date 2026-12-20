"""Case 0x442CA0: CChatBuffer::ClearMessages (exe) vs the port.

exe 0x442CA0 / ours ?ClearMessages@CChatBuffer@@QAEXXZ (0x49a970).
void thiscall ret 0: guard cmp [esi+0xC],0 jle -> straight to the
m_nMessageCount zero; else loop per node: destroy the head data
(CString dtor + operator delete), drop the head (exe CALLS
CObList::RemoveHead 0x7fbe77 each iteration; ours has it fully
INLINED: mov eax,[ecx]/mov [esi+4],eax head advance, je tail-clear
else [eax+4]=0 prev-clear, push 0xC sized ??3@YAXPAXI@Z of the
12-byte node, dec [esi+0xC], cmp/jg back-edge 0x49a980), then
mov [esi+0x1C],0 and ret.

Seams (same decisions as c442C30, its sibling):
1.  exe RemoveHead is a ONE-SIDED inline_ok store_this stub
    mimicking ours' inline unlink through ecx (head/tail cleared,
    count decremented) -- the real VC6 RemoveHead maintains the
    m_pNodeFree/m_pBlocks free list (this+0x10/+0x14) which ours'
    compat CList never writes despite carrying the members.
2.  operator delete is inline_ok no-op on both sides (exe 0x7fc984
    1-arg cdecl; ours ??3@YAXPAXI@Z 2-arg sized -- arg-count
    mismatch, teardown only); the CString dtor is a COMPARED pair
    (same name both sides).
3.  exe SEH + ours /GS cookie + SEH frame are stack traffic,
    exempt.

Sets cover the guard arm (count 0 -> no loop, m_nMessageCount
zeroed) and the full one-node teardown (dtor + delete + inline
unlink + loop-exit cmp 0).  A multi-node set would need a
call-index-aware RemoveHead stub (the static store spec cannot
track iterations; the exe's RemoveHead takes no POSITION arg so
machine.py's dynamic 'remove_at' action cannot be aimed at the
current head) -- omitted: iteration 2+ re-enters the exact
instruction stream iteration 1 covers (only the bare jg back-edge
0x49a9ca is unexercised), noted here rather than faked with a
loop that double-destroys a node.

Fixture: this blob 0x20 (list head +4 / tail +8 / count +0xC /
m_nMessageCount +0x1C -- identical offsets both sides, confirmed
from ours 0x49a970: cmp [esi+0xC],0 / mov [esi+4],eax /
mov [esi+0x1C],0); one 12-byte node with next=0 (so ours' inline
head-advance takes the je tail-clear arm, matching the exe stub's
head/tail-zero stores) and data = planted non-null constant
(pulled through the compared dtor pair as its ecx).  No vtable
dword is read or written.
"""

import struct

# exe-side seams, frozen listing literals (exe 0x442CA0 + callees)
EXE_REMOVEHEAD = 0x7FBE77    # CObList::RemoveHead (exe-only call)
EXE_CSTR_DTOR = 0x7FCC1A
EXE_DELETE = 0x7FC984

CASE = {
    'name': 'CChatBuffer::ClearMessages',
    'short': 'drop every message, zero m_nMessageCount',
    'exe': 0x442CA0,
    'ours': ('map', '?ClearMessages@CChatBuffer@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChatBuffer',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {
        'rh_orig': EXE_REMOVEHEAD,
        'dtor_orig': EXE_CSTR_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'del_orig': EXE_DELETE,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    node = blk_alloc(0x10)       # the single list node
    data = blk_alloc(0x20)       # the node's CString payload
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this + 4, pack('<I', node if inp['count0'] else 0))
    m.uc.mem_write(this + 8, pack('<I', node if inp['count0'] else 0))
    m.uc.mem_write(this + 0xC, pack('<i', inp['count0']))
    m.uc.mem_write(this + 0x1C, pack('<i', inp['count0']))
    m.uc.mem_write(node + 0, pack('<I', 0))          # pNext = NULL
    m.uc.mem_write(node + 4, pack('<I', 0))          # pPrev = NULL
    m.uc.mem_write(node + 8, pack('<I', inp['data']))

    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # mimic ours' INLINED RemoveHead (exe still calls it): empty
        # list state + count decrement, through ecx
        m.add_stub({'name': 'CObList::RemoveHead', 'kind': 'code',
                    'addr': addrs['rh_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True, 'action': 'store_this',
                    'stores': [(4, 4, 0), (8, 4, 0),
                               (0xC, 4, inp['count0'] - 1)]})
    return m


SETS = {
    # empty list: guard arm only, m_nMessageCount zeroed
    'clear-empty': dict(count0=0, data=0),
    # one message: full teardown (dtor + delete + inline unlink),
    # loop-exit cmp 0, m_nMessageCount 1 -> 0
    'clear-one': dict(count0=1, data=0x5A5A5A5A),
}
