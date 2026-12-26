"""0x4F6D40 CMessage101::CMessage101(a1, caller, target, a4) -- ctor.

Field-store ctor (docs/evidence/4F6D40.md): inlined CMessage base ctor
([this+8]=caller, [this+4]=target) then the two BOOLEAN bytes
field_C (+0xC) and field_D (+0xD), vtable, ret 0x10.  Ours
(src/CMessage.cpp:27697) matches positionally.

VC6 pushes BOOLEAN params as dwords with dead high bytes, so the
width-garbage set drives a1/a4 with nonzero high words: a correct side
stores only the low byte.  Verdict rides on final state (EQUAL(state))
because MSVC stores the vptr at a different point in the write order.
"""

import struct

CASE = {
    'name': 'CMessage101::CMessage101',
    'short': 'CMessage101-ctor',
    'exe': 0x4F6D40,
    'ours': 'CMessage101::CMessage101',
    'convention': 'thiscall',
    'this_class': 'CMessage101',
    'this_size': 0x10,
    'members': ('field_C', 'field_D'),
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
    a4 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('a1', a1, 4, 'val'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val'), ('a4', a4, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.set_arg('a4', 0, struct.pack('<I', inp['a4']))
    return m


SETS = {
    'set1-distinct': dict(a1=1, caller=1001, target=1002, a4=0),
    'set2-zero': dict(a1=0, caller=0, target=0, a4=0),
    'set3-negative': dict(a1=1, caller=-1, target=-2, a4=1),
    'set4-extremes': dict(a1=1, caller=0x7FFFFFFF, target=-0x80000000, a4=0),
    # BOOLEAN high-word garbage: only the low byte may land in field_C/field_D
    'set5-width-garbage': dict(a1=0x100, caller=7, target=8, a4=0x201),
}
