"""0x5800E0 CProjectileWhirlwind::PickWanderPoint(BOOLEAN bReverse) -> CPoint.

exe (objdump 0x5800E0-0x580227, jump table 0x58022C): thiscall, hidden
sret first ([esp+4]), the BOOLEAN at [esp+8]; `ret 8`, eax = sret.
  cmp BYTE PTR [esp+8],1; jne seeded
  reverse: push [this+0xCC], push [this+0xC8] (m_targetPos by value);
    call 0x52A480 (CProjectile::GetDirection); movsx; +8; signed % 16
  seeded: push [this+0x356]; call 0x7E8153 (srand); call 0x7E8160
    (rand); [this+0x356] = eax; signed % 16
  cmp eax,0xF; ja default; jmp [eax*4+0x58022C] -> (dx, dy) per index:
    0 (0,27) 1 (-10,18) 2 (-19,14) 3 (-25,8) 4 (-20,0) 5 (-25,-8)
    6 (-19,-14) 7 (-10,-18) 8 (0,-27) 9 (10,-18) 10 (19,-14) 11 (25,-8)
    12 (20,0) 13 (25,8) 14 (19,14) 15 (10,18)
  push 100, dy, dx, this+6 (&m_pos), sret; call 0x5847B0; add esp,0x14
The fork (Deoroot/iwd2-re) spelled the table mirrored ((12-n) mod 16);
ours follows the exe.

Stubs / watches:
  srand -- exe 0x7E8153 / ours iwd2r_srand (compat/mfc.h maps srand):
    stubbed, its seed argument compared (proves m_wanderSeed is read).
  rand -- exe 0x7E8160 / ours iwd2r_rand: stubbed to the set's roll;
    the roll is stored back to m_wanderSeed (state lane) and indexes the
    table.
  CProjectile::GetDirection -- exe 0x52A480 / ours the map symbol:
    stubbed (thiscall, CPoint by value = 2 dwords, pop 8) to the set's
    heading; its arguments compare (m_targetPos read by value).
  IcewindMisc::sub_5847B0 -- runs NATIVE both sides (its own case
    c5847b0 is all-EQUAL) under a watch, so the (dx, dy, 100) step it is
    handed is compared directly, and the scaled point lands in the sret
    block (compared in the arg lane).

Layout: field_mapped -- ours' CProjectileWhirlwind tail sits later than
the exe's (m_wanderSeed exe +0x356, ours read live from the PDB), so the
seed store is reconciled through the member map, never a pinned offset.

MEASURED (oracle emu, 2026-12-17): 26/26 EQUAL.

Undriven arm: the exe's `ja` default (heading outside 0..15) feeds the
bReverse stack slot as the step -- reachable only if GetDirection
returned below -8, which its rose never does (0..15), and rand() is
non-negative.  Ours does not mirror that uninitialised-local arm; no set
drives it.

Sets cover every one of the 16 headings through the seeded roll (rolls
chosen so roll % 16 walks 0..15, including 0 and 0x7FFF), the reverse
path with headings 0, 7, 8, 15 (wrap of +8), a bReverse byte of 2 (not
TRUE -> seeded path) and garbage upper bytes over a TRUE byte.
"""

import struct

CASE = {
    'name': 'CProjectileWhirlwind::PickWanderPoint',
    'short': 'Whirlwind::PickWanderPoint',
    'exe': 0x5800E0,
    'ours': 'CProjectileWhirlwind::PickWanderPoint',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': ('m_pos', 'm_targetPos', 'm_wanderSeed'),
    'field_mapped': True,
    'extra': {
        'srand_orig': 0x7E8153,
        'srand_ours': ('map', '?iwd2r_srand@@YAXI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'dir_orig': 0x52A480,
        'dir_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
        'step_orig': 0x5847B0,
        'step_ours': ('map', '?sub_5847B0@IcewindMisc@@SA?AVCPoint@@ABV2@HHH@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sret = blk_alloc(8)
    flag = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret, 8, 'ref'), ('bReverse', flag, 4, 'val')])
    m.uc.mem_write(sret, struct.pack('<ii', 0x5A5A5A5A, 0x5A5A5A5A))
    m.set_arg('bReverse', 0, struct.pack('<I', inp['flag']))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_targetPos'], struct.pack('<ii', inp['tx'], inp['ty']))
    m.set_this(off['m_wanderSeed'], struct.pack('<I', inp['seed']))

    m.add_stub({'name': 'srand', 'kind': 'code',
                'addr': addrs['srand_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['roll']}})
    m.add_stub({'name': 'CProjectile::GetDirection', 'kind': 'code',
                'addr': addrs['dir_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp['heading']}})
    m.add_watch({'name': 'IcewindMisc::sub_5847B0',
                 'addr': addrs['step_' + side], 'conv': 'cdecl', 'nargs': 5})
    return m


B = dict(flag=0, px=1000, py=800, tx=300, ty=200, seed=0x1234,
         roll=0, heading=0)

SETS = {}
# the seeded roll over every heading (roll % 16 == n), mixed magnitudes
for _n, _roll in enumerate((0, 0x11, 0x22, 0x103, 0x7FF4, 0x15, 0x2346,
                            0x7, 0x18, 0x7FF9, 0x4A, 0x1B, 0x10C, 0x3D,
                            0x5E, 0x7FFF)):
    SETS['seeded-dir%02d' % _n] = dict(B, roll=_roll, seed=0x100 + _n)
SETS.update({
    # seed 0 / negative-looking seed pass straight to srand
    'seeded-seed0': dict(B, seed=0, roll=0x29),
    'seeded-seed-hi': dict(B, seed=0xFFFFFFFF, roll=0x2C),
    # bReverse: heading + 8, wrapped mod 16
    'reverse-h0': dict(B, flag=1, heading=0),
    'reverse-h7': dict(B, flag=1, heading=7),
    'reverse-h8': dict(B, flag=1, heading=8),
    'reverse-h15': dict(B, flag=1, heading=15),
    'reverse-h4-neg-pos': dict(B, flag=1, heading=4, px=-50, py=-70,
                               tx=-400, ty=900),
    # the byte compares == 1: 2 is not TRUE -> the seeded path
    'flag2-seeded': dict(B, flag=2, roll=0x35),
    # garbage upper bytes over a TRUE byte -> still the reverse path
    'flag-garbage-reverse': dict(B, flag=0xABCDEF01, heading=3),
    # garbage upper bytes over a FALSE byte -> seeded
    'flag-garbage-seeded': dict(B, flag=0xABCDEF00, roll=0x3A),
})
