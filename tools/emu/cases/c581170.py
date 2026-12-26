"""0x581170 CProjectile8515DC::Fire: the base Fire with every argument, then the
effects at once."""
import projectile_model as pm

CASE = {
    'name': 'CProjectile8515DC::Fire',
    'short': 'base Fire, then DeliverEffects',
    'exe': 0x581170,
    'ours': ('map', '?Fire@CProjectile8515DC@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile8515DC',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos',),
    'field_mapped': True,
    'extra': pm.extra('SingleFire'),
    'returns': 'void',
}

SETS = {
    'object': dict(source=7, target=9, x=100, y=200, height=4, type=2),
    'point': dict(source=-1, target=-1, x=-5, y=0x7FFFFFFF, height=-3, type=-1),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [
        ('pArea', 0x4000), ('source', inp['source']), ('target', inp['target']),
        ('x', inp['x']), ('y', inp['y']), ('nHeight', inp['height']), ('nType', inp['type'])])
    k.vcall(0x78, 'DeliverEffects')
    k.stubs('SingleFire')
    return k.m
