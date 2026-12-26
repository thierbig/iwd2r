"""0x4F6760 CMessageUnlock::ctor(flags, caller, target).

Row-5 shape (flat inline ctor, no stubs), smallest CMessage variant.
Exe 0x4F6760: caller (param_2) -> +8, target (param_3) -> +4, vtable
0x848C74, param_1 -> +0xC (m_dwFlags), `ret` (docs/evidence/4F6760.md,
Callees None).  Ours (src/CMessage.cpp:22178) identical; members
m_dwFlags@0xC -> this_size 0x10, identity map (m_targetId 0x4 /
m_sourceId 0x8).  Args are plain 'val' cells in declaration order; no
stubs -- the whole 0x10-byte this block is compared bytewise in
final_state.  vptr_norm on, returns 'ptr'.  Expected
'EQUAL(state,layout)'.

Sets: typical, zero, extremes.
"""

import struct

CASE = {
    'name': 'CMessageUnlock::CMessageUnlock',
    'short': 'CMsgUnlock::ctor',
    'exe': 0x4F6760,
    'ours': 'CMessageUnlock::CMessageUnlock',
    'convention': 'thiscall',
    'this_class': 'CMessageUnlock',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags'),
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
    for name in ('flags', 'caller', 'target'):
        args[name] = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(n, args[n], 4, 'val')
                 for n in ('flags', 'caller', 'target')])
    for name in ('flags', 'caller', 'target'):
        m.set_arg(name, 0, struct.pack('<I', inp[name] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-typical': dict(flags=0x00000003, caller=0x222, target=0x333),
    'set2-zero': dict(flags=0, caller=0, target=0),
    'set3-extremes': dict(flags=0xFFFFFFFF, caller=-1, target=-2147483648),
}
