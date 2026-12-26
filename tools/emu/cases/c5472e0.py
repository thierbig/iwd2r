"""0x5472E0 CRuleTables::GetSpecializationIndex(nClass, nSpecialization), __thiscall ret 8.

The index of a specialization mask: Mystra 2 and Helm 3 for paladins (masks 4
and 2), evoker 5 and illusionist 6 for wizards (masks 0x800 and 0x400).
Every class with a specialization and one without, over every mask bit.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x5472E0, 'CRuleTables', name='GetSpecializationIndex',
               sig='QBEEEI@Z', returns='u8', this_size=0x40)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, a, b = blk_alloc(0x40), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nClass', a, 4, 'val'), ('arg', b, 4, 'val')])
    m.set_arg('nClass', 0, struct.pack('<I', inp['cls']))
    m.set_arg('arg', 0, struct.pack('<I', inp['arg']))
    return m


SETS = {f'set-class{c}-{v:x}': dict(cls=c, arg=v)
        for c in (3, 6, 7, 11, 5) for v in [0] + [1 << k for k in range(25)]}
