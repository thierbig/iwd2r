"""0x580600 CProjectileWallOfMoonlight::Fire: one wall at a time (the counter at 0x8E52EC); the
corners from the source's place to the target point, the base Fire, and the
wall stands at the target point.

Kept divergence: on the two early exits the original leaks the projectile, and
with no source its counter stays up, so no wall ever comes again. Ours deletes
it, and the destructor takes it off the counter; the counter of 'no-source' is
therefore not compared."""
import projectile_model as pm

CASE = {
    'name': 'CProjectileWallOfMoonlight::Fire',
    'short': 'one wall at a time; corners, base Fire, stand at the target',
    'exe': 0x580600,
    'ours': ('map', '?Fire@CProjectileWallOfMoonlight@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileWallOfMoonlight',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos', 'm_targetMap'),
    'field_mapped': True,
    'extra': {
        **pm.extra('GetShare', 'ReleaseShare', 'SetCorners', 'SingleFire'),
        'count_orig': 0x8E52EC,
        'count_ours': ('map', '?dword_8E52EC@CInfGame@@2HA'),
    },
    'returns': 'void',
}

SETS = {
    'first': dict(count=0, rc=()),
    'after-negative': dict(count=-1, rc=()),
    'second': dict(count=1, rc=()),
    'no-source': dict(count=0, rc=(pm.BAD,)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [
        ('pArea', 0x4000), ('source', 3), ('target', -1), ('x', 700), ('y', 650), ('nHeight', 5), ('nType', 6)])
    count = addrs['count_' + side]
    k.w32(count, inp['count'])
    k.object(3, pos=(100, 200))
    k.rcs = {3: list(inp['rc'])}

    def destroy(m, a):
        k.w32(count, k.r32(count) - 1)
        return 0, None

    k.vcall(0x00, 'Destroy', 1, destroy)
    k.stubs('GetShare', 'ReleaseShare', 'SetCorners', 'SingleFire',
            SetCorners=lambda m, a: (0, [k.is_member(a[0], 'm_targetMap'), k.point(a[1]), k.point(a[2])]))
    if not inp['rc']:
        k.m.at_end.append(lambda: ['walls', [k.r32(count)]])
    return k.m
