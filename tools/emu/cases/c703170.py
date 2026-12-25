"""0x703170 CGameSprite::IsSpellSchool(this, BYTE school), __thiscall ret 4.

TRUE when the wizard specialization's own school is asked for.  The exe pairs
mask 0x400 (illusionist) with school 6 (0x7031E7-0x7031EC) and 0x800 (evoker)
with school 5 (0x703202-0x703207).  Every mask bit against every school.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x703170, 'CGameSprite', name='IsSpellSchool', sig='QAEHE@Z',
               this_size=0x900)
SPECIALIZATION = 0x80C          # m_baseStats.m_specialization


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, a = blk_alloc(0x900), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x900, [('school', a, 4, 'val')])
    m.set_this(SPECIALIZATION, struct.pack('<I', inp['spec']))
    m.set_arg('school', 0, struct.pack('<I', inp['school']))
    return m


SETS = {f'set-{s:x}-{k}': dict(spec=s, school=k)
        for s in [0, 0x7FC0] + [0x40 << b for b in range(9)] for k in range(11)}
