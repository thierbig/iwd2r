"""0x6BB190 CGameAnimationTypeMonsterQuadrant::CalculateFxRectMax(this, rFx, ptReference, posZ)

Evidence docs/evidence/6BB190.md: the body is six constant stores --
*param_2 = 0x200 ; param_2[1] = 0x200 (the reference point is written
FIRST) ; param_1[1] = 0 ; *param_1 = 0 ; param_1[2] = 0x400 ;
param_1[3] = 0x400 -- never reading rFx, ptReference, posZ or this.
The vanilla linker folded this one body into the Monster and
MonsterQuadrant vtables (slot 0xB0, entries 0x85B11C / 0x85B544); ours
resolves the Quadrant symbol from the map (MSVC may fold identically,
the name still resolves).

posZ is declared LONG in our header (src/CGameAnimationType.h:369) but
the vanilla vtable entry pops two stack args, not three -- the third
argument is dead on both sides; the push/pop delta is stack traffic
the runner filters.  The sets vary posZ only to prove the stores are
constants and not reads of it.

Expected behaviour is the exe's store order and values: ptReference
(0x200, 0x200) first, then rFx (0, 0, 0x400, 0x400) in left, top,
right, bottom word order -- which ours transcribes literally
(src/CGameAnimationTypeMonsterQuadrant.cpp:312).  Poisoned argument
blocks pin every store as an observed write and prove no read-back.
Returns 'void'.
"""

import struct


CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::CalculateFxRectMax',
    'short': 'Quadrant::CalculateFxRectMax',
    'exe': 0x6BB190,
    'ours': 'CGameAnimationTypeMonsterQuadrant::CalculateFxRectMax',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 16,                             # body ignores this
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    this = blk_alloc(16)
    rfx = blk_alloc(16)
    pt = blk_alloc(8)
    pz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 16,
                [('rFx', rfx, 16, 'ref'), ('ptReference', pt, 8, 'ref'),
                 ('posZ', pz, 4, 'val')])
    m.set_arg('rFx', 0, b'\xCC' * 16)
    m.set_arg('ptReference', 0, b'\xCC' * 8)
    m.set_arg('posZ', 0, struct.pack('<I', inp['posz'] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-posz-0':   dict(posz=0),
    'set2-posz-1':   dict(posz=1),
    'set3-posz-neg': dict(posz=-1),
    'set4-posz-max': dict(posz=0x7FFFFFFF),
    'set5-posz-ff':  dict(posz=0xFFFFFFFF),
}
