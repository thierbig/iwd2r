"""0x4F6720 CMessageTriggerStatus::ctor(flags, trapActivated, trapDetected, caller, target).

Row-5 shape (flat inline ctor, no stubs) with two WORD params.  Exe
0x4F6720: caller (param_4) -> +8, target (param_5) -> +4, vtable
0x848C3C, param_1 -> +0xC (dword flags), param_3 -> +0x10 (word,
m_trapDetected), param_2 -> +0x12 (word, m_trapActivated) -- the two
16-bit stores are the only ordering-sensitive part, and the byte
compare catches a swap (the sets use different values for the two
words).  Ours (src/CMessage.cpp:22029) identical: declaration order
(flags, trapActivated, trapDetected, caller, target), members
m_dwFlags@0xC / m_trapDetected@0x10 / m_trapActivated@0x12 ->
this_size 0x14, identity map (m_targetId 0x4 / m_sourceId 0x8).

Args are plain 'val' cells in declaration order (WORD params stored
16-bit by both sides; fixture cells are dwords whose low half is what
each side reads, so no high-word garbage enters the compare).  No
stubs -- the whole 0x14-byte this block is compared bytewise in
final_state.  vptr_norm on, returns 'ptr'.  Expected
'EQUAL(state,layout)'.

Sets: typical flags, all-zero, extremes (0xFFFFFFFF / 0xFFFF words).
"""

import struct

CASE = {
    'name': 'CMessageTriggerStatus::CMessageTriggerStatus',
    'short': 'CMsgTriggerStatus::ctor',
    'exe': 0x4F6720,
    'ours': 'CMessageTriggerStatus::CMessageTriggerStatus',
    'convention': 'thiscall',
    'this_class': 'CMessageTriggerStatus',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags',
                'm_trapDetected', 'm_trapActivated'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    args = {}
    for name in ('flags', 'trapActivated', 'trapDetected', 'caller', 'target'):
        blk = blk_alloc(4)
        args[name] = blk
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [(n, args[n], 4, 'val')
                 for n in ('flags', 'trapActivated', 'trapDetected',
                           'caller', 'target')])
    for name in ('flags', 'trapActivated', 'trapDetected', 'caller', 'target'):
        m.set_arg(name, 0, struct.pack('<I', inp[name] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-typical': dict(flags=0x00000007, trapActivated=1, trapDetected=2,
                         caller=0x222, target=0x333),
    'set2-zero': dict(flags=0, trapActivated=0, trapDetected=0,
                      caller=0, target=0),
    'set3-extremes': dict(flags=0xFFFFFFFF, trapActivated=0xFFFF,
                          trapDetected=0xFFFF, caller=-1, target=-2147483648),
}
