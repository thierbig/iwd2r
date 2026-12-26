"""0x55F5E0 IcewindCGameEffectSummon constructor (ITEM_EFFECT*, const CPoint&
source, LONG sourceID, CPoint target), __thiscall ret 14h.

The base constructor (0x48C310) is told that the effect uses dice (0x55F5E9
push 1); the two summon fields start at 0.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x55F5E0, 'IcewindCGameEffectSummon', returns='ptr', vptr_norm=True,
               this_size=0x194, extra={
                   'base_orig': 0x48C310,
                   'base_ours': ('map', '??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z'),
               })
CASE['ours'] = ('map', '??0IcewindCGameEffectSummon@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@@Z')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x194)
    blocks = [('effect', blk_alloc(0x30), 0x30, 'ref'), ('source', blk_alloc(8), 8, 'ref')]
    blocks += [(n, blk_alloc(4), 4, 'val') for n in ('sourceID', 'x', 'y')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x194, blocks)
    for n in ('sourceID', 'x', 'y'):
        m.set_arg(n, 0, struct.pack('<i', inp[n]))
    m.set_this(0x18C, b'\xCC' * 8)
    m.add_stub(dict(name='CGameEffect', kind='code', addr=addrs['base_' + side],
                    conv='thiscall', nargs=6, pop=24, default={'ret': this}))
    return m


SETS = {'set1': dict(sourceID=0x21, x=300, y=-4)}
