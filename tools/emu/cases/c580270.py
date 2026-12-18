"""0x580270 CProjectileWhirlwind::OnArrival() -- vtable 0x851444 slot 0x70.

exe (objdump 0x580270-0x5802AC): sub esp,8; push 0 (bReverse FALSE);
lea eax,[esp+8] (the local CPoint as sret); call 0x5800E0
(PickWanderPoint); [this+0xC8] = [eax]; [this+0xCC] = [eax+4]
(m_targetPos); call 0x7E8160 (rand); cdq; idiv 50; add edx,50;
[this+0x2B2] = edx (m_nLegBudget); ret.

Stubs:
  PickWanderPoint -- exe 0x5800E0 / ours the map symbol: thiscall, sret
    + BOOLEAN (pop 8; the flag compared at the byte), writes the set's
    point into the sret slot and returns it (ret 'arg0'); its own case
    c5800e0 covers the body.
  rand -- exe 0x7E8160 / ours iwd2r_rand: the set's roll.

Sets drive rolls 0, 49, 50, 99, 0x7FFF (the % 50 edges) and points with
negative / large coordinates.  field_mapped: members compared through
the member map (m_targetPos, m_nLegBudget).

MEASURED (oracle emu, 2026-12-17): 6/6 EQUAL(layout).
"""

import struct

CASE = {
    'name': 'CProjectileWhirlwind::OnArrival',
    'short': 'Whirlwind::OnArrival',
    'exe': 0x580270,
    'ours': 'CProjectileWhirlwind::OnArrival',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': ('m_targetPos', 'm_nLegBudget'),
    'field_mapped': True,
    'extra': {
        'pick_orig': 0x5800E0,
        'pick_ours': ('map', '?PickWanderPoint@CProjectileWhirlwind@@QAE?AVCPoint@@E@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(off['m_targetPos'], struct.pack('<ii', 0x111, 0x222))
    m.set_this(off['m_nLegBudget'], struct.pack('<i', 7))
    m.add_stub({'name': 'CProjectileWhirlwind::PickWanderPoint', 'kind': 'code',
                'addr': addrs['pick_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0xFF],
                'ret': 'arg0',
                'default': {'writes': [(0, [inp['x'] & 0xFFFFFFFF,
                                            inp['y'] & 0xFFFFFFFF])]}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['roll']}})
    return m


SETS = {
    'roll0': dict(x=500, y=400, roll=0),
    'roll49': dict(x=-20, y=1300, roll=49),
    'roll50': dict(x=0, y=0, roll=50),
    'roll99': dict(x=0x7FFF, y=-0x8000, roll=99),
    'roll-max': dict(x=-1, y=-1, roll=0x7FFF),
    'roll-mid': dict(x=123456, y=-654321, roll=1234),
}
