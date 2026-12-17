"""0x589FF0 CInfButtonArray::sub_589FF0(this, BYTE bPush, BYTE bAll) --
the state-stack pop/unwind (evidence docs/evidence/589FF0.md).

Exe 0x589FF0 (thiscall, ret 8): field_19B2 == 0 -> return. bAll != 1:
pop one entry from the original's stack container (cursor [this+0x1992]
-> value, advance by 4, field_19B2--); when that empties the container it
frees the block through operator_delete (0x7FC984): [0x1996] array cell
block and the spare pointer [0x19AA], and zeroes the two 16-byte iterator
blocks at 0x198A..0x199A and 0x199A..0x19AA; then SetState(value, bPush)
(0x589110). (The bAll == 1 unwind branch and the multi-entry cursor case
are not driven -- see below.)

Ours (src/CInfButtonArray.cpp:1081): field_19B2 != 0, bAll == FALSE ->
nState = m_stateStack.RemoveHead() (compat CList node delete), field_19B2
= GetCount(), SetState(nState, bPush). Fixture: the single-entry list at
the live CList offset (head=tail=node, count=1) on ours; the exe
container's cursor/cell/spare pointers on the exe side; both zero the
container state on the one-entry pop, so the final state is all-zero
either side. Exe-only operator_delete and ours-only sized node delete are
inline_ok frees; SetState is the compared stub (nState and bPush args
match). Sets: the field_19B2 == 0 early return, and one-entry pops with
bPush 0/1/0xFF. Not driven: bAll == 1 (the full unwind path exercises
the original's two-iterator deque with block-splice helpers 0x5969F0/
0x596A80 and range destruction 0x596250/0x596670 that no non-empty
CList fixture can reproduce), and multi-entry pops (exe writes the
advanced raw iterator pointer at 0x1992 which field-maps onto ours'
m_nCount with a different value). returns 'void'.
"""

import struct

CASE = {
    'name': 'CInfButtonArray::sub_589FF0',
    'short': 'InfButtonArray::popState',
    'exe': 0x589FF0,
    'ours': ('map', '?sub_589FF0@CInfButtonArray@@QAEXEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfButtonArray',
    'this_size': 0x1A00,
    'members': ('m_stateStack', 'field_19B2'),
    'field_mapped': False,
    'extra': {
        'setstate_orig': 0x589110,
        'setstate_ours': ('map', '?SetState@CInfButtonArray@@QAEHHE@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bPush', blk_alloc(4), 4, 'val'),
                 ('bAll', blk_alloc(4), 4, 'val')])
    m.set_arg('bPush', 0, p('<I', inp['bPush']))
    m.set_arg('bAll', 0, p('<I', inp['bAll']))
    off = ctx['off'][side]
    stackoff = off['m_stateStack']
    m.set_this(off['field_19B2'], p('<I', inp['count']))
    if inp['count']:
        if side == 'orig':
            cur = blk_alloc(0x20)
            m.uc.mem_write(cur, p('<I', inp['nState'] & 0xFFFFFFFF))
            cell = blk_alloc(0x10)
            blk = blk_alloc(0x20)
            m.uc.mem_write(cell, p('<I', blk))
            spare = blk_alloc(0x20)
            m.set_this(stackoff + 0xC, p('<I', cur))
            m.set_this(stackoff + 0x10, p('<I', cell))
            m.set_this(stackoff + 0x24, p('<I', spare))
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs['del_orig'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': 'free',
                        'inline_ok': True})
        else:
            node = blk_alloc(0x20)
            m.uc.mem_write(node, p('<III', 0, 0, inp['nState'] & 0xFFFFFFFF))
            m.set_this(stackoff + 4, p('<I', node))
            m.set_this(stackoff + 8, p('<I', node))
            m.set_this(stackoff + 0xC, p('<I', 1))
            m.set_this(stackoff + 0x18, p('<I', 10))
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs['del_ours'], 'conv': 'cdecl',
                        'nargs': 2, 'pop': 0, 'action': 'free',
                        'inline_ok': True})
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs['dels_ours'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': 'free',
                        'inline_ok': True})
    m.add_stub({'name': 'CInfButtonArray::SetState', 'kind': 'code',
                'addr': addrs['setstate_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    return m


SETS = {
    'A-empty-early': dict(count=0, bPush=0, bAll=0, nState=5),
    'B-pop-push0': dict(count=1, bPush=0, bAll=0, nState=5),
    'C-pop-push1': dict(count=1, bPush=1, bAll=0, nState=0x123),
    'D-pop-push-ff': dict(count=1, bPush=0xFF, bAll=0, nState=0xFFFFFFFF),
}
