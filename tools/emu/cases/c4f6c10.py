"""0x4F6C10 CMessageSetProtagonist::CMessageSetProtagonist -- ctor.

Exe body 0x4F6C10..0x4F6C2D (docs/evidence/4F6C10.md, confirmed by
disassembly): [esp+4] (first declared arg = caller) -> this+8
(m_sourceId, store at 0x4F6C1A), [esp+8] (target) -> this+4
(m_targetId, 0x4F6C21), [esp+0xC] (nId) -> this+0xC (0x4F6C2A), vtable
0x848FA8 -> this+0, ret 0xC.  Ours used to declare (nId, caller,
target), which put nId in the exe's caller slot at the ABI level; fixed
to the exe order (caller, target, nId).  Every remaining exe-visible
call site passes triplicate equal values, so no object state changes.

The sets take distinct values per slot so the store map itself is what
is verified; verdict rides on final state (vptr_norm: the vtable store
is per-image and never matches by value).
"""

import struct

CASE = {
    'name': 'CMessageSetProtagonist::CMessageSetProtagonist',
    'short': 'CMessageSetProtagonist-ctor',
    'exe': 0x4F6C10,
    'ours': 'CMessageSetProtagonist::CMessageSetProtagonist',
    'convention': 'thiscall',
    'this_class': 'CMessageSetProtagonist',
    'this_size': 0x10,
    'members': ('m_nId',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('caller', a1, 4, 'val'), ('target', a2, 4, 'val'),
                 ('nId', a3, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.set_arg('nId', 0, struct.pack('<i', inp['nId']))
    return m


SETS = {
    # distinct per slot: pins the store map (caller->+8, target->+4, nId->+C)
    'set1-distinct': dict(caller=101, target=202, nId=303),
    'set2-zero': dict(caller=0, target=0, nId=0),
    'set3-negative': dict(caller=-1, target=-2, nId=-3),
    'set4-extremes': dict(caller=0x7FFFFFFF, target=-0x80000000, nId=0x7FFFFFFE),
}
