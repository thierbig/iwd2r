"""0x4F6AF0 CMessageSetTimeStop::ctor(time, caller, target).

Row-14 shape (c4f6760: flat 3-arg inline ctor, no stubs).  Exe
0x4F6AF0: caller (param_2) -> +8, target (param_3) -> +4, vtable
0x84D344, param_1 -> +0xC (m_time), `ret` (docs/evidence/4F6AF0.md,
Callees None).  Ours (src/CMessage.cpp:25940) identical; members
m_time@0xC -> this_size 0x10, identity map (m_targetId 0x4 /
m_sourceId 0x8).  Args are plain 'val' cells in declaration order; no
stubs -- the whole 0x10-byte this block is compared bytewise in
final_state.  vptr_norm on, returns 'ptr'.  Expected
'EQUAL(state,layout)'.

Sets: typical, zero, extremes.
"""

import struct

CASE = {
    'name': 'CMessageSetTimeStop::CMessageSetTimeStop',
    'short': 'CMsgSetTimeStop::ctor',
    'exe': 0x4F6AF0,
    'ours': 'CMessageSetTimeStop::CMessageSetTimeStop',
    'convention': 'thiscall',
    'this_class': 'CMessageSetTimeStop',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_time'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    args = {}
    for name in ('time', 'caller', 'target'):
        args[name] = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(n, args[n], 4, 'val') for n in ('time', 'caller', 'target')])
    for name in ('time', 'caller', 'target'):
        m.set_arg(name, 0, struct.pack('<i', inp[name]))
    return m


SETS = {
    'set1-typical': dict(time=600, caller=0x222, target=0x333),
    'set2-zero': dict(time=0, caller=0, target=0),
    'set3-extremes': dict(time=-1, caller=-2147483648, target=2147483647),
}
