"""0x4F6C30 CMessageStartCombatMusic::CMessageStartCombatMusic -- ctor.

Exe 0x4F6C30: first declared arg -> m_sourceId (+8, store at 0x4F6C3A),
second -> m_targetId (+4, 0x4F6C41), third -> m_slot (+0xC, 0x4F6C4A);
vtable 0x848DE4 stored at +0, ret 0xC. Ours matches after the arg-order
fix (commit fbb653d80).
"""
import struct

CASE = {
    'name': 'CMessageStartCombatMusic::CMessageStartCombatMusic',
    'short': 'CMessageStartCombatMusic-ctor',
    'exe': 0x4F6C30,
    'ours': 'CMessageStartCombatMusic::CMessageStartCombatMusic',
    'convention': 'thiscall',
    'this_class': 'CMessageStartCombatMusic',
    'this_size': 0x10,
    'members': ('m_slot',),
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
                 ('slot', a3, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.set_arg('slot', 0, struct.pack('<i', inp['slot']))
    return m


SETS = {
    'set1-distinct': dict(caller=101, target=202, slot=303),
    'set2-zero': dict(caller=0, target=0, slot=0),
    'set3-negative': dict(caller=-1, target=-2, slot=-3),
    'set4-extremes': dict(caller=0x7FFFFFFF, target=-0x80000000, slot=0x7FFFFFFE),
}
