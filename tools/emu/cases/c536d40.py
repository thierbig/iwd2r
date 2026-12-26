"""0x536D40 CProjectile84DA4C::AIUpdate (the cow of SPWI299): it follows its
target and falls m_speed a tick; at the ground it arrives; it goes away with its
target or when the target leaves the area."""
import projectile_model as pm

CASE = {
    'name': 'CProjectile84DA4C::AIUpdate',
    'short': 'fall on the target, m_speed a tick',
    'exe': 0x536D40,
    'ours': ('map', '?AIUpdate@CProjectile84DA4C@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile84DA4C',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_targetId', 'm_speed', 'm_animation', 'm_sound', 'm_bSparkle',
                'm_nSparkleColour', 'm_pArea'),
    'field_mapped': True,
    'extra': pm.extra('GetShare', 'ReleaseShare', 'SetCoordinates', 'Sparkle'),
    'returns': 'void',
}

W = dict(ts=(0, 0), z=400, speed=20, target=4, gone=0, area=0x4000, sparkle=0)
SETS = {
    'fall': W,
    'fall-sparkle': dict(W, sparkle=1),
    'fall-no-target': dict(W, target=-1),
    'ground': dict(W, z=20),
    'just-above': dict(W, z=21),
    'below': dict(W, z=-3),
    'target-gone': dict(W, gone=1),
    'target-elsewhere': dict(W, area=0x5000),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    k.time_stop(*inp['ts'])
    if not inp['gone']:
        k.object(4, pos=(700, 650), area=inp['area'])
    k.set('m_pos', 'ii', 100, 200)
    k.set('m_posZ', 'i', inp['z'])
    k.set('m_id', 'i', 0x55)
    k.set('m_targetId', 'i', inp['target'])
    k.set('m_speed', 'h', inp['speed'])
    k.set('m_bSparkle', 'I', inp['sparkle'])
    k.set('m_nSparkleColour', 'H', 7)
    k.set('m_pArea', 'I', 0x4000)
    anim = k.alloc(0x10)
    k.w32(anim, k.vtable({0: ('FrameAdvance', 0, None)}))
    k.set('m_animation', 'I', anim)
    k.vcall(0x70, 'OnArrival')
    k.vcall(0x74, 'RemoveSelf')
    k.stubs('GetShare', 'ReleaseShare', 'SetCoordinates', 'Sparkle')
    return k.m
