"""0x547470 CRuleTables::GetSpecializationMask(nClass, nIndex), __thiscall ret 8.

The reverse of 0x5472E0: paladin 2 is Mystra (mask 4) and 3 Helm (mask 2),
wizard 5 is the evoker (0x800) and 6 the illusionist (0x400).
Every class with a specialization and one without, over every index.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x547470, 'CRuleTables', name='GetSpecializationMask',
               sig='QBEIEE@Z', returns='u32', this_size=0x40)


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
        for c in (3, 6, 7, 11, 5) for v in range(11)}
