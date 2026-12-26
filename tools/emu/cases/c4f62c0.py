"""0x4F62C0 CMessageSpritePetrify::ctor(bPetrify, caller, target).

Vanilla 0x4F62C0 is fully inline (evidence "Callees: None"): byte arg1
-> +0xC, arg2 (caller) -> +8, arg3 (target) -> +4, vtable 0x84D2D4 -> +0.
Ours (src/CMessage.cpp:20023) runs the real CMessage base ctor first
(m_sourceId=caller at +8, m_targetId=target at +4) then stores m_bPetrify
and its own vptr -- same final state, so the expected verdict is a
state-level equal ('EQUAL(state,layout)') rather than write-order EQUAL:
codegen drift, not a behavioral difference (the c4f6b60/c4f6bc0
precedent).

vptr_norm is on because the two images necessarily store different
own-image vptr values into this+0.  m_targetId/m_sourceId/m_bPetrify sit
at identical offsets 0x4/0x8/0xC on both sides (identity field map).
Arg order is the declaration order (src/CMessage.h:1534):
(bPetrify, caller, target) so [esp+4]=bPetrify as vanilla expects.

Returns 'ptr' -- a ctor has no declared return, but both images hand
`this` back in EAX (orig `mov eax,ecx` at 0x4F62C4), so the case
declares 'ptr': both sides must return the same normalized `this`.
"""

import struct

CASE = {
    'name': 'CMessageSpritePetrify::CMessageSpritePetrify',
    'short': 'CMsgSpritePetrify::ctor',
    'exe': 0x4F62C0, 'ours': 'CMessageSpritePetrify::CMessageSpritePetrify',
    'convention': 'thiscall', 'this_class': 'CMessageSpritePetrify',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bPetrify'),
    'field_mapped': True, 'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('bPetrify', a1, 4, 'val'),
                 ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('bPetrify', 0, struct.pack('<I', inp['bPetrify'] & 0xFFFFFFFF))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-plain': dict(bPetrify=1, caller=0x222, target=0x333),
    'set2-zero-negative': dict(bPetrify=0, caller=-1, target=-3),
    # byte edge 0xFF + INT_MIN/MAX ids
    'set3-byte-edge': dict(bPetrify=0xFF, caller=-2147483648,
                           target=2147483647),
}
