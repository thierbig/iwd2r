"""0x4F6E20 CMessage107::CMessage107(a1, caller, target) -- ctor.

Field-store ctor (docs/evidence/4F6E20.md): inlined CMessage base ctor
([this+8]=caller, [this+4]=target) then field_C (+0xC, BYTE) = first
declared arg; ret 0xC.  Ours (src/CMessage.cpp:28877 area, definition
at 0x4F6E20 mirror) matches positionally.

VC6 pushes the BYTE param as a dword with dead high bytes; the
width-garbage set drives a1=0x100 so a correct side stores only the
low byte.  Verdict rides on final state (EQUAL(state)).
"""

import struct

CASE = {
    'name': 'CMessage107::CMessage107',
    'short': 'CMessage107-ctor',
    'exe': 0x4F6E20,
    'ours': 'CMessage107::CMessage107',
    'convention': 'thiscall',
    'this_class': 'CMessage107',
    'this_size': 0x10,
    'members': ('field_C',),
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
                [('a1', a1, 4, 'val'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-distinct': dict(a1=0x2A, caller=1001, target=1002),
    'set2-zero': dict(a1=0, caller=0, target=0),
    'set3-negative': dict(a1=0xFF, caller=-1, target=-2),
    'set4-extremes': dict(a1=0x7F, caller=0x7FFFFFFF, target=-0x80000000),
    # BYTE high-word garbage: only the low byte may land in field_C
    'set5-width-garbage': dict(a1=0x100, caller=7, target=8),
}
