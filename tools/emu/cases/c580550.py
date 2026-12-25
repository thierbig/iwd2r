"""0x580550 CProjectileWallOfMoonlight::AIUpdate: the wall goes when its life is over or its
target map is done; once landed it lives one tick less and serves its target
map; then the single-target tick. The original has RemoveSelf inlined, so its
RemoveFromArea stands for ours' RemoveSelf."""
import projectile_model as pm

CASE = {
    'name': 'CProjectileWallOfMoonlight::AIUpdate',
    'short': 'life of the wall, its target map, the base tick',
    'exe': 0x580550,
    'ours': ('map', '?AIUpdate@CProjectileWallOfMoonlight@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileWallOfMoonlight',
    'this_size': pm.THIS_SIZE,
    'members': ('m_id', 'm_nLifetime', 'field_2B2', 'm_targetMap'),
    'field_mapped': True,
    'extra': pm.extra('SingleAIUpdate', 'MapService', 'GameDelete'),
    'returns': 'void',
}

W = dict(ts=(0, 0), life=50, landed=1, done=0)
SETS = {
    'burn': W,
    'last': dict(W, life=1),
    'over': dict(W, life=0),
    'negative': dict(W, life=-2),
    'done': dict(W, done=1),
    'in-flight': dict(W, landed=0),
    'time-stop': dict(W, ts=(1, 99)),
    'time-stop-own': dict(W, ts=(1, 0x55)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    k.time_stop(*inp['ts'])
    k.set('m_id', 'i', 0x55)
    k.set('m_nLifetime', 'i', inp['life'])
    k.set('field_2B2', 'B', inp['landed'])
    k.set('m_targetMap', 'I', k.vtable({0: ('MapService', 0, None)}))
    k.m.set_this(k.off['m_targetMap'] + k.at('IcewindCProjectileTargetMap', 'm_bDone', 0x30), bytes([inp['done']]))
    k.vcall(0x00, 'Destroy', 1, k._helper)
    k.vcall(0x48 if side == 'orig' else 0x74, 'RemoveSelf')
    k.stubs('SingleAIUpdate', 'MapService', 'GameDelete')
    return k.m
