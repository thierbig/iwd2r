"""0x55B010 IcewindCProjectileWallTargetMap::SetCorners: the four corners of a
wall across the way from the source to the target. No stub: the direction and
distance helpers run on both sides, and the stored members are compared."""
import projectile_model as pm

CASE = {
    'name': 'IcewindCProjectileWallTargetMap::SetCorners',
    'short': 'corners of the wall, relative to the source',
    'exe': 0x55B010,
    'ours': ('map', '?SetCorners@IcewindCProjectileWallTargetMap@@QAEXABVCPoint@@0@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileWallTargetMap',
    'this_size': pm.THIS_SIZE,
    'members': ('m_nRange', 'field_34', 'field_36', 'field_3A', 'm_corners'),
    'field_mapped': True,
    'extra': pm.extra(),
    'returns': 'void',
}

S, D = (1000, 900), 120
SETS = {
    **{f'way-{i:02d}': dict(src=S, dst=(S[0] + x, S[1] + y), length=140, width=20) for i, (x, y) in enumerate((
        (0, D), (-50, D), (-D, D), (-D, 40), (-D, 0), (-D, -40), (-D, -D), (-50, -D),
        (0, -D), (50, -D), (D, -D), (D, -40), (D, 0), (D, 40), (D, D), (50, D)))},
    'same-point': dict(src=S, dst=S, length=140, width=20),
    'near-origin': dict(src=(3, 2), dst=(90, 70), length=140, width=20),
    'long': dict(src=S, dst=(1300, 1000), length=0x7FFF, width=300),
    'no-size': dict(src=S, dst=(1300, 1000), length=0, width=0),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx, [('ptSource', 0), ('ptTarget', 0)])
    for (_n, block, _s, _v), pt in zip(k.m.arg_blocks, (inp['src'], inp['dst'])):
        cell = k.alloc(8)
        k.w32(cell, *pt)
        k.w32(block, cell)
    k.set('m_nRange', 'H', inp['length'])
    k.set('field_36', 'i', inp['width'])
    return k.m
