# Emulator case: CProjectile851554::CProjectile851554 (exe 0x580C00) --
# the MFMissT wanderer projectile ctor (sizeof 0x2E4, vtable 0x851554),
# the last and leanest of the base-map wanderer family.
#
# Shape (docs/evidence/580C00.md): zero-arg thiscall ctor, straight-line,
# no branch in 0x580C00-0x580CBD.  Calls the CProjectileSingleTarget base
# (0x578110, CResRef temp "MFMissT"), constructs the embedded base strike
# tracker IcewindCProjectileTargetMap at this+0x2AE (0x55ACC0 -- the map
# ctor's byte default arg is staged at [esp+0x20], never pushed), then
# arms in the exe's own store order: vtable 0x851554, WORD field_1D8=1
# (one direction; the walls seed sixteen), m_speed doubled as a native
# WORD shift (20 -> 40), tracker owner=this (map+0x04), m_visualEffect.
# sub_586A90(TRUE) at +0x2A2, tracker m_nRange=70 (map+0x32), then
# m_bHasHeight(+0x16A)=TRUE, field_1C2(+0x1C2)=TRUE, and m_fireSoundRef
# (+0x152)="TRA_55".  No CSound member and no loop-fire store -- this
# class adds only the tracker map to the base.
#
# Stub policy (c5802b0/c57d390 pattern, same file CProjectile.cpp):
#   - base ctor stubbed BOTH sides (ret ecx) -- the exe passes a "MFMissT"
#     CResRef temp by value; its inner stores are the callee's, not ours.
#   - IcewindCProjectileTargetMap ctor stubbed BOTH sides (NOT inline_ok,
#     arg_masks [0], default ret 0) -- a real callee on both sides, so the
#     stdlib map representation hides inside the stub and the ctor's own
#     tracker-arming stores (through the nested offsets) stay in the
#     compared lane (c57d390 pattern, the same exe callee 0x55ACC0: the
#     staged default arg is not pushed, so nargs 0 pop 0 matches both
#     call sites and ESP stays balanced).
#   - CResRef temp ctor 0x78A9D0 and operator= 0x78AD40 run REAL on the exe
#     side (pure 8-byte copies, c57aeb0 policy: do not stub); ours folds
#     both inline.  m_fireSoundRef is preseeded with distinctive bytes so
#     the write compares either way.
#   - sub_586A90 runs REAL on both sides (0xC-byte POD 3-store method;
#     c574140 policy -- stubbing it would hide the observable).
#
# The this block is sized max(exe 0x2E4, ctx['our_end']) (c509730 pattern).

import struct

CASE = {
    'name': 'CProjectile851554::CProjectile851554',
    'short': '851554::ctor',
    'exe': 0x580C00,
    'ours': ('map', '??0CProjectile851554@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile851554',
    'this_size': 0x2E4,
    'members': ('m_speed', 'm_fireSoundRef', 'field_1D8', 'm_bHasHeight',
                'field_1C2', 'm_targetMap', 'm_visualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'mapctor_orig': 0x55ACC0,
        'mapctor_ours': ('map', '??0IcewindCProjectileTargetMap@@QAE@XZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    # the exe base ctor stamps m_speed = 20 before the body doubles it
    # (shl WORD [esi+0x70], 1... here mov ax / shl ax,1) -- the base is
    # stubbed, so preseed the stamp
    m.set_this(off['m_speed'], p('<H', inp['speed0']))
    m.set_this(off['m_fireSoundRef'], p('<8B', *([inp['res0']] * 8)))

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    # arg_masks [0] + default ret 0, not 'ret':'ecx': the tracker embed
    # drifts by name between the layouts (IcewindCProjectileTargetMap.h
    # "members drift by name"), so both the receiver arg and the receiver
    # returned by a 'ret':'ecx' stub would compare a drifting address.
    m.add_stub({'name': 'IcewindCProjectileTargetMap::'
                'IcewindCProjectileTargetMap',
                'kind': 'code', 'addr': addrs['mapctor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0},
                'arg_masks': [0]})
    return m


SETS = {
    'set1-speed-20': dict(speed0=0x14, res0=0xEE),
    'set2-speed-max': dict(speed0=0x7FFF, res0=0x11),
    'set3-speed-ffff': dict(speed0=0xFFFF, res0=0xA5),
    'set4-speed-zero': dict(speed0=0, res0=0x5A),
}
