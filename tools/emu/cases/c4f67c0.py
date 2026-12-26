"""0x4F67C0 CMessageVisibilityMapMove::ctor(moveOn, caller, target).

Row-14 shape (c4f6760: flat 3-arg inline ctor, no stubs) with a BYTE
param.  Exe 0x4F67C0: caller (param_2) -> +8, target (param_3) -> +4,
vtable 0x84C3C4, param_1 -> +0xC as a ONE-BYTE store
(`*(undefined1 *)(in_ECX + 3) = param_1`, docs/evidence/4F67C0.md,
Callees None).  Ours (src/CMessage.cpp:22599) identical: BOOLEAN
m_moveOntoList@0xC, one-byte store both sides -- bytes +0xD..+0xF stay
zero in both images (this_size 0x10, identity map m_targetId 0x4 /
m_sourceId 0x8).  Args are plain 'val' cells in declaration order; no
stubs -- the whole 0x10-byte this block is compared bytewise in
final_state.  vptr_norm on, returns 'ptr'.  Expected
'EQUAL(state,layout)'.

Sets: moveOn 1, 0, 0xFF (byte-width saturation).
"""

import struct

CASE = {
    'name': 'CMessageVisibilityMapMove::CMessageVisibilityMapMove',
    'short': 'CMsgVisibilityMapMove::ctor',
    'exe': 0x4F67C0,
    'ours': 'CMessageVisibilityMapMove::CMessageVisibilityMapMove',
    'convention': 'thiscall',
    'this_class': 'CMessageVisibilityMapMove',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_moveOntoList'),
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
    for name in ('moveOn', 'caller', 'target'):
        args[name] = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(n, args[n], 4, 'val')
                 for n in ('moveOn', 'caller', 'target')])
    for name in ('moveOn', 'caller', 'target'):
        m.set_arg(name, 0, struct.pack('<I', inp[name] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-typical': dict(moveOn=1, caller=0x222, target=0x333),
    'set2-zero': dict(moveOn=0, caller=0, target=0),
    'set3-extremes': dict(moveOn=0xFF, caller=-1, target=-2147483648),
}
