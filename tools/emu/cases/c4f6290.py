"""0x4F6290 CMessageSpawnPtSpawn::ctor(const CPoint& pt, caller, target).

Vanilla 0x4F6290 is fully inline (evidence "Callees: None"): derefs the
CPoint argument pointer -- *param_1 (x) -> +0xC, param_1[1] (y) -> +0x10
-- then caller -> +8, target -> +4, vtable 0x848D00 -> +0.  Ours
(src/CMessage.cpp:24569) takes `const CPoint&` and runs the real CMessage
base ctor first (m_sourceId=caller at +8, m_targetId=target at +4) then
copies the point and stores its own vptr -- same final state, so the
expected verdict is a state-level equal ('EQUAL(state,layout)') rather
than write-order EQUAL: codegen drift, not a behavioral difference (the
c4f6b60/c4f6bc0 precedent).

vptr_norm is on because the two images necessarily store different
own-image vptr values into this+0.  m_targetId/m_sourceId/m_ptFacingTowards
sit at identical offsets 0x4/0x8/0xC on both sides (identity field map;
CPoint is two aligned LONGs on both).  The point argument is passed by
'ref' (a pointer on both images) and seeded as a case block.
Arg order is the declaration order (src/CMessage.h:2131):
(pt, caller, target) so [esp+4]=&pt as vanilla expects.

Returns 'ptr' -- a ctor has no declared return, but both images hand
`this` back in EAX (orig `mov eax,ecx` at 0x4F6294), so the case declares
'ptr': both sides must return the same normalized `this`.
"""

import struct

CASE = {
    'name': 'CMessageSpawnPtSpawn::CMessageSpawnPtSpawn',
    'short': 'CMsgSpawnPtSpawn::ctor',
    'exe': 0x4F6290, 'ours': 'CMessageSpawnPtSpawn::CMessageSpawnPtSpawn',
    'convention': 'thiscall', 'this_class': 'CMessageSpawnPtSpawn',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_ptFacingTowards'),
    'field_mapped': True, 'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pt = blk_alloc(8)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('ptFacingTowards', pt, 8, 'ref'),
                 ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.uc.mem_write(pt, struct.pack('<ii', inp['x'], inp['y']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-plain': dict(x=100, y=200, caller=0x222, target=0x333),
    'set2-negative': dict(x=-1, y=-700, caller=-4, target=-3),
    'set3-extremes': dict(x=2147483647, y=-2147483648, caller=0, target=0),
}
