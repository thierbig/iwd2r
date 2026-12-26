"""0x4F6DC0 CMessage120::CMessage120(idPlayer, a2, caller, target) -- ctor.

Field-store ctor (docs/evidence/4F6DC0.md): m_idPlayer (+0xC, DWORD) =
first declared arg, field_10 (+0x10, byte) = second, on top of the
inlined CMessage base ctor ([this+8]=caller, [this+4]=target); ret
0x10.  Ours (src/CMessage.cpp:28285) matches positionally -- note the
idPlayer param comes BEFORE caller/target here.

BOOLEAN high-word garbage set proves only the low byte lands in
field_10.  Verdict rides on final state (EQUAL(state)).
"""

import struct

CASE = {
    'name': 'CMessage120::CMessage120',
    'short': 'CMessage120-ctor',
    'exe': 0x4F6DC0,
    'ours': 'CMessage120::CMessage120',
    'convention': 'thiscall',
    'this_class': 'CMessage120',
    'this_size': 0x14,
    'members': ('m_idPlayer', 'field_10'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    aid = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    a4 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('idPlayer', aid, 4, 'val'), ('a2', a2, 4, 'val'),
                 ('caller', a3, 4, 'val'), ('target', a4, 4, 'val')])
    m.set_arg('idPlayer', 0, struct.pack('<I', inp['idPlayer']))
    m.set_arg('a2', 0, struct.pack('<I', inp['a2']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-distinct': dict(idPlayer=1001, a2=1, caller=2001, target=2002),
    'set2-zero': dict(idPlayer=0, a2=0, caller=0, target=0),
    'set3-negative': dict(idPlayer=0xFFFFFFFF, a2=1, caller=-1, target=-2),
    'set4-extremes': dict(idPlayer=0x7FFFFFFF, a2=0,
                          caller=0x7FFFFFFF, target=-0x80000000),
    # BOOLEAN high-word garbage: only the low byte may land in field_10
    'set5-width-garbage': dict(idPlayer=5, a2=0x100, caller=6, target=7),
}
