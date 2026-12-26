"""0x4F6E00 CMessageSetAreaExplored::CMessageSetAreaExplored(bExplored, caller, target).

Field-store ctor (docs/evidence/4F6E00.md): inlined CMessage base ctor
([this+8]=caller, [this+4]=target) then m_bExplored (+0xC, BOOLEAN
byte) = first declared arg; ret 0xC.  Ours (src/CMessage.cpp:28877)
matches positionally.

BOOLEAN high-word garbage set proves only the low byte lands in
m_bExplored.  Verdict rides on final state (EQUAL(state)).
"""

import struct

CASE = {
    'name': 'CMessageSetAreaExplored::CMessageSetAreaExplored',
    'short': 'CMessageSetAreaExplored-ctor',
    'exe': 0x4F6E00,
    'ours': 'CMessageSetAreaExplored::CMessageSetAreaExplored',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaExplored',
    'this_size': 0x10,
    'members': ('m_bExplored',),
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
                [('bExplored', a1, 4, 'val'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('bExplored', 0, struct.pack('<I', inp['bExplored']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-distinct': dict(bExplored=1, caller=1001, target=1002),
    'set2-zero': dict(bExplored=0, caller=0, target=0),
    'set3-negative': dict(bExplored=1, caller=-1, target=-2),
    'set4-extremes': dict(bExplored=0, caller=0x7FFFFFFF, target=-0x80000000),
    # BOOLEAN high-word garbage: only the low byte may land in m_bExplored
    'set5-width-garbage': dict(bExplored=0x100, caller=7, target=8),
}
