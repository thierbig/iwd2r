"""0x5776E0 CProjectileBigBoulder::AIUpdate: time stop; one frame; at the
target the screen shakes (30, 30, -30), the boulder arrives and goes; else it
moves and, every m_nTriggerInterval ticks, applies to the targets around it."""
import projectile_model as pm

CASE = {
    'name': 'CProjectileBigBoulder::AIUpdate',
    'short': 'flight with a strike every interval; arrival shakes the screen and ends it',
    'exe': 0x5776E0,
    'ours': ('map', '?AIUpdate@CProjectileBigBoulder@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileBigBoulder',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_sourceId', 'm_targetPos', 'm_speed', 'm_animation', 'm_sound',
                'm_nTriggerInterval', 'm_nTriggerCountdown'),
    'field_mapped': True,
    # The arrival path builds CMessageScreenShake inline (new is inline-ok).
    # VC6 folds the dead base-ctor vptr store away; ours keeps the
    # base-then-derived pair (two image vftable addresses at +0 of the
    # message). vptr_norm zaps both sides' in-image pointer values so the
    # sequences compare by shape; the extra ours-only store survives the zap
    # and lands the three arrival sets at EQUAL(state,layout), not EQUAL.
    'vptr_norm': True,
    'extra': pm.extra('AddMessage', 'SetCoordinates'),
    'returns': 'void',
}

W = dict(ts=(0, 0), pos=(100, 100), target=(500, 400), speed=20, countdown=5, interval=8, hit=())
SETS = {
    'fly': W,
    'fly-strike-none': dict(W, countdown=1),
    'fly-strike-two': dict(W, countdown=1, hit=(0x111, 0x222)),
    'fly-late-strike': dict(W, countdown=-4, hit=(5,)),
    'arrive': dict(W, target=(110, 105), countdown=1, hit=(5,)),
    'arrive-edge': dict(W, target=(121, 100)),
    'fly-edge': dict(W, target=(122, 100)),
    'arrive-vertical-edge': dict(W, target=(100, 115)),
    'fly-vertical-edge': dict(W, target=(100, 84)),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    k.time_stop(*inp['ts'])
    k.set('m_pos', 'ii', *inp['pos'])
    k.set('m_posZ', 'i', 17)
    k.set('m_id', 'i', 0x55)
    k.set('m_sourceId', 'i', 0x3211)
    k.set('m_targetPos', 'ii', *inp['target'])
    k.set('m_speed', 'h', inp['speed'])
    k.set('m_nTriggerInterval', 'i', inp['interval'])
    k.set('m_nTriggerCountdown', 'i', inp['countdown'])
    anim = k.alloc(0x10)
    k.w32(anim, k.vtable({0: ('FrameAdvance', 0, None)}))
    k.set('m_animation', 'I', anim)
    k.vcall(0x70, 'OnArrival')
    k.vcall(0x74, 'RemoveSelf')
    k.vcall(0x84, 'UpdateBasedOnTargetPoint', 2)
    k.target_list(inp['hit'])
    k.stubs('AddMessage', 'SetCoordinates')
    return k.m
