# Emulator case: CProjectileWallOfFire::CProjectileWallOfFire
# (exe 0x581CA0) -- the stationary fire-wall projectile ctor
# (CProjectileWallOfFire, sizeof 0x374, vtable 0x851664), the moonlight
# wall's fire sibling (clone of c5802b0.py).
#
# Shape (docs/evidence/581CA0.md): zero-arg thiscall ctor, straight-line
# body (no jcc in 0x581CA0-0x581DA6).  Calls the CProjectileSingleTarget
# base (0x578110, CResRef temp "WoFireX"), constructs the embedded
# IcewindCProjectileWallTargetMap at this+0x2B4 (the derived wall ctor
# 0x55AF40) and the loop sound's CSound at this+0x310 (CSound ctor
# 0x7A8BB0), then arms the wall in the exe's own store order:
# m_nLifetime(+0x2AE)=500, field_2B2=0, vtable 0x851664, WORD
# field_1D8=0x10 (sixteen directions), tracker owner=this (+0x2B8),
# m_nRange(+0x2E6)=70, field_36(+0x2EA)=20, m_strikeInterval(+0x2D4)=20
# (all four around the single eax=0x14 -- the FIRE delta vs the
# moonlight wall's per-victim cap +0x2D8=1, which this ctor does NOT
# store; the derived map ctor's default stands), m_servicePeriod(+0x2CC)=5
# (stored before the copy-from-back), m_visualEffect.sub_586A90(TRUE) at
# +0x2A2, speed x3 as a native WORD imul on +0x70, field_1DE=0 (cleared
# BEFORE the speed store back), m_bHasHeight(+0x16A)=FALSE,
# field_1C2(+0x1C2)=0, m_fireSoundRef(+0x152)="AFT_P21",
# m_loopFireSound(+0x15A)=TRUE.  Unlike the sibling, +0x2A0 is NEVER
# stored (no clear) -- it is left out of 'members' so the case does not
# pin a value the exe never writes.
#
# Stub policy (c5802b0 clone, same file CProjectile.cpp):
#   - base ctor stubbed BOTH sides (ret ecx) -- the exe passes a "WoFireX"
#     CResRef temp by value; its inner stores are the callee's, not ours.
#   - IcewindCProjectileWallTargetMap ctor stubbed BOTH sides (NOT
#     inline_ok, arg_masks [0]) -- a real callee on both sides, so the
#     stdlib map representation hides inside the stub and the ctor's own
#     tracker-arming stores (through the nested offsets) stay in the
#     compared lane (c5806c0 pattern).
#   - CSound ctor stubbed BOTH sides (ret ecx, arg_masks [0]) -- the
#     loop-sound embed drifts by name (exe +0x310, ours +0x30C); masking
#     the receiver keeps the call site compared (c5802b0 precedent).
#   - CResRef temp ctor 0x78A9D0 and operator= 0x78AD40 run REAL on the exe
#     side (pure 8-byte copies, c57aeb0 policy: do not stub); ours folds
#     both inline.  m_fireSoundRef is preseeded with distinctive bytes so
#     the write compares either way.
#   - sub_586A90 runs REAL on both sides (0xC-byte POD 3-store method;
#     c574140 policy -- stubbing it would hide the observable).
#
# The this block is sized max(exe 0x374, ctx['our_end']) (c509730 pattern).

import struct

CASE = {
    'name': 'CProjectileWallOfFire::CProjectileWallOfFire',
    'short': 'WallOfFire::ctor',
    'exe': 0x581CA0,
    'ours': ('map', '??0CProjectileWallOfFire@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileWallOfFire',
    'this_size': 0x374,
    'members': ('m_speed', 'm_fireSoundRef', 'm_nLifetime', 'field_2B2',
                'field_1D8', 'field_1DE', 'm_bHasHeight', 'field_1C2',
                'm_loopFireSound', 'm_targetMap',
                'm_visualEffect', 'm_loopSound'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'mapctor_orig': 0x55AF40,
        'mapctor_ours': ('map',
                         '??0IcewindCProjectileWallTargetMap@@QAE@XZ'),
        'sndctor_orig': 0x7A8BB0,
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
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

    # the exe base ctor stamps m_speed = 20 before the body triples it
    # (imul WORD [esi+0x70], 3) -- the base is stubbed, so preseed the stamp
    m.set_this(off['m_speed'], p('<H', inp['speed0']))
    m.set_this(off['m_fireSoundRef'], p('<8B', *([inp['res0']] * 8)))

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'IcewindCProjectileWallTargetMap::'
                'IcewindCProjectileWallTargetMap',
                'kind': 'code', 'addr': addrs['mapctor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'CSound::CSound',
                'kind': 'code', 'addr': addrs['sndctor_' + side],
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
