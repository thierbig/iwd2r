"""0x5737F0 CProjectileFieryCloud::AIUpdate: the area projectile's flight, then
its own clock: at every 100th tick after the burst (not the first) the sound
ARE_M05a and a secondary projectile at everyone in range and in sight."""
import projectile_model as pm

CASE = {
    'name': 'CProjectileFieryCloud::AIUpdate',
    'short': 'flight as the base; after the burst a strike at ticks 100, 200, ...',
    'exe': 0x5737F0,
    'ours': ('map', '?AIUpdate@CProjectileFieryCloud@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileFieryCloud',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_targetPos', 'm_speed', 'm_animation', 'm_sound', 'm_bSparkle',
                'm_nSparkleColour', 'm_pArea', 'm_posVertList', 'm_targetType', 'm_nRadius', 'm_terrainTable',
                'm_bCheckForNonSprites', 'm_bExploded', 'm_bTravels', 'm_bAnimation1', 'm_animation1',
                'm_bAnimation2', 'm_animation2', 'm_nDuration', 'm_nTriggerCountdown', 'field_65E'),
    'field_mapped': True,
    # PlaySound's ours map name gains an A (mmsystem.h renames the token);
    # the shared FUNCS entry still carries the source spelling, so pin the
    # explicit pair here (same shape as c56f820 et al.).
    'extra': dict(
        pm.extra('GetAllInRange', 'GetAllInRangeBack', 'SetCoordinates', 'Sparkle'),
        PlaySound_orig=0x52A4E0,
        PlaySound_ours=('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
    ),
    'returns': 'void',
}

W = dict(ts=(0, 0), pos=(100, 100), target=(500, 400), speed=20, exploded=1, travels=1, sparkle=0,
         anim=(0, 0), tick=50, duration=900, front=(), back=(), nonsprites=0)
SETS = {
    'burn': W,
    'burn-anim1': dict(W, anim=(1, 0)),
    'burn-anim2': dict(W, anim=(0, 1)),
    'first-tick': dict(W, tick=0),
    'strike-none': dict(W, tick=100),
    'strike': dict(W, tick=300, front=(0x11, 0x22), back=(0x33,), nonsprites=1),
    'tick-99': dict(W, tick=99, front=(1,)),
    'tick-101': dict(W, tick=101, front=(1,)),
    'last-tick': dict(W, duration=1),
    'last-tick-strike': dict(W, duration=1, tick=200, back=(0x44,)),
    'fly': dict(W, exploded=0),
    'fly-sparkle': dict(W, exploded=0, sparkle=1),
    'arrive': dict(W, exploded=0, target=(105, 101)),
    'no-travel': dict(W, exploded=0, travels=0),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    k.time_stop(*inp['ts'])
    k.set('m_pos', 'ii', *inp['pos'])
    k.set('m_posZ', 'i', 17)
    k.set('m_id', 'i', 0x55)
    k.set('m_targetPos', 'ii', *inp['target'])
    k.set('m_speed', 'h', inp['speed'])
    k.set('m_bSparkle', 'I', inp['sparkle'])
    k.set('m_nSparkleColour', 'H', 7)
    k.set('m_pArea', 'I', 0x4000)
    k.set('m_posVertList', 'I', 0x777)
    k.set('m_nRadius', 'H', 0x1234)
    k.set('m_bCheckForNonSprites', 'I', inp['nonsprites'])
    k.set('m_bExploded', 'I', inp['exploded'])
    k.set('m_bTravels', 'B', inp['travels'])
    k.set('m_bAnimation1', 'I', inp['anim'][0])
    k.set('m_bAnimation2', 'I', inp['anim'][1])
    k.set('m_nDuration', 'i', inp['duration'])
    k.set('m_nTriggerCountdown', 'i', 1)            # not this class's clock
    k.set('field_65E', 'I', inp['tick'])
    anim = k.alloc(0x10)
    k.w32(anim, k.vtable({0: ('FrameAdvance', 0, None)}))
    k.set('m_animation', 'I', anim)
    k.set('m_animation1', 'I', k.vtable({0: ('FrameAdvance1', 0, None)}))
    k.set('m_animation2', 'I', k.vtable({0: ('FrameAdvance2', 0, None)}))
    k.front, k.back = inp['front'], inp['back']
    k.vcall(0x70, 'OnArrival')
    k.vcall(0x74, 'RemoveSelf')
    k.vcall(0x84, 'UpdateBasedOnTargetPoint', 2)
    k.vcall(0x98, 'CreateSecondary', 1)
    k.stubs('GetAllInRange', 'GetAllInRangeBack', 'PlaySound', 'SetCoordinates', 'Sparkle')
    return k.m
