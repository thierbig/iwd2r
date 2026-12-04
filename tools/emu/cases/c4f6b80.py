"""0x4F6B80 CMessage95::CMessage95(link1Id, link2Id, caller, target).

Pure field-store ctor, no calls (exe 0x4F6B80-0x4F6BA7): [eax+8]=arg3
(m_sourceId=caller), [eax+4]=arg4 (m_targetId=target) -- the inlined
CMessage base ctor -- then [eax+0xC]=arg1, [eax+0x10]=arg2 (m_link1Id/
m_link2Id, src/CMessage.h:1757), finally [eax]=0x84d37c (vtable) and
`ret 0x10`.  Ours (src/CMessage.cpp:25777) is CMessage(caller, target)
plus the two link stores; MSVC stores the vptr first, so the write
ORDER diverges on the vtable store and the verdict rides on final
state (EQUAL(state)).

Returns 'ptr' -- a ctor hands back `this` in EAX on both sides;
normalized through the region mapping both give 'this'.
vptr_norm: the vtable store is per-image and can never match by value.
"""

import struct

CASE = {
    'name': 'CMessage95::CMessage95',
    'short': 'CMessage95-ctor',
    'exe': 0x4F6B80,
    'ours': 'CMessage95::CMessage95',
    'convention': 'thiscall',
    'this_class': 'CMessage95',
    'this_size': 0x14,
    'members': ('m_link1Id', 'm_link2Id'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    a4 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('link1Id', a1, 4, 'val'), ('link2Id', a2, 4, 'val'),
                 ('caller', a3, 4, 'val'), ('target', a4, 4, 'val')])
    m.set_arg('link1Id', 0, struct.pack('<i', inp['link1']))
    m.set_arg('link2Id', 0, struct.pack('<i', inp['link2']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary in-game ids
    'set1-normal': dict(link1=101, link2=202, caller=1001, target=1002),
    # all zero
    'set2-zero': dict(link1=0, link2=0, caller=0, target=0),
    # all negative (-1 broadcast-style ids)
    'set3-negative': dict(link1=-1, link2=-1, caller=-1, target=-1),
    # LONG_MAX/LONG_MIN on each argument, mixed across slots
    'set4-extremes': dict(link1=0x7FFFFFFF, link2=-0x80000000,
                          caller=0x7FFFFFFE, target=-0x80000000 + 1),
}
