"""0x575C90 CProjectileTremor::Fire: the screen shakes for the source
(0x5705D0), then the area projectile's own Fire 0x56F820 with every argument."""
import projectile_model as pm

CASE = {
    'name': 'CProjectileTremor::Fire',
    'short': 'screen shake, then CProjectileArea::Fire with the same arguments',
    'exe': 0x575C90,
    'ours': ('map', '?Fire@CProjectileTremor@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileTremor',
    'this_size': pm.THIS_SIZE,
    'members': ('m_pos',),
    'field_mapped': True,
    'extra': pm.extra('ScreenShake', 'AreaFire'),
    'returns': 'void',
}

SETS = {
    'point': dict(source=7, target=-1, x=100, y=200, height=0, type=0),
    'object': dict(source=-1, target=9, x=-5, y=0x7FFFFFFF, height=-3, type=-1),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [
        ('pArea', 0x4000), ('source', inp['source']), ('target', inp['target']),
        ('x', inp['x']), ('y', inp['y']), ('nHeight', inp['height']), ('nType', inp['type'])])
    k.stubs('ScreenShake', 'AreaFire')
    return k.m
