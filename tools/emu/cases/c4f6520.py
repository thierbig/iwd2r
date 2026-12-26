"""0x4F6520 CMessageStopFollow::ctor(caller, target).

Vanilla 0x4F6520 is fully inline (evidence "Callees: None"): arg1
(caller) -> +8, arg2 (target) -> +4, vtable 0x847BD4 -> +0; the class
adds no members beyond the CMessage base (src/CMessage.h:1677), so the
object is 0xC bytes.  Ours (src/CMessage.cpp:21907) is an empty derived
ctor running the real CMessage base ctor (m_sourceId=caller at +8,
m_targetId=target at +4) and storing its own vptr -- same final state,
so the expected verdict is a state-level equal ('EQUAL(state,layout)')
rather than write-order EQUAL: codegen drift, not a behavioral
difference (the c4f6b60/c4f6bc0 precedent, and the direct c4f6390
clone for the sibling StartFollow).

vptr_norm is on because the two images necessarily store different
own-image vptr values into this+0.  m_targetId/m_sourceId sit at
identical offsets 0x4/0x8 on both sides (identity field map).  Arg
order is the declaration order (src/CMessage.h:1679): (caller, target)
so [esp+4]=caller as vanilla expects.

Returns 'ptr' -- a ctor has no declared return, but both images hand
`this` back in EAX (orig `mov eax,ecx` at 0x4F6524), so the case
declares 'ptr': both sides must return the same normalized `this`.
"""

import struct

CASE = {
    'name': 'CMessageStopFollow::CMessageStopFollow',
    'short': 'CMsgStopFollow::ctor',
    'exe': 0x4F6520, 'ours': 'CMessageStopFollow::CMessageStopFollow',
    'convention': 'thiscall', 'this_class': 'CMessageStopFollow',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True, 'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('caller', a1, 4, 'val'), ('target', a2, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-plain': dict(caller=0x222, target=0x333),
    'set2-negative': dict(caller=-1, target=-3),
    'set3-extremes': dict(caller=-2147483648, target=2147483647),
}
