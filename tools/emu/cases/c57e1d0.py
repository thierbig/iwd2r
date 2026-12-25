"""0x57E1D0 CProjectile85112C::DeliverEffects: when the SOURCE is a sprite
(exe 0x57E2AE-0x57E2BD gates on the first GetShare's pointer, not the target),
every effect gets the saving throw 8 if the target is the source's enemy and 0
otherwise, then CProjectile::DeliverEffects.

Kept divergence: on the sprite path the original never gives its two shares
back (0x57E360-0x57E36D has no ReleaseShare); ours always does, so ReleaseShare
is left out of the comparison in the sets that arrive at the releases
(inline_ok)."""
import projectile_model as pm

CASE = {
    'name': 'CProjectile85112C::DeliverEffects',
    'short': 'saving throw 8 against an enemy, 0 otherwise, then the base',
    'exe': 0x57E1D0,
    'ours': ('map', '?DeliverEffects@CProjectile85112C@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile85112C',
    'this_size': pm.THIS_SIZE,
    'members': ('m_sourceId', 'm_targetId', 'm_effectList'),
    'field_mapped': True,
    'extra': pm.extra('GetShare', 'ReleaseShare', 'BaseDeliver', 'IsFriend', 'IsEnemy'),
    'returns': 'void',
}

W = dict(kind=pm.SPRITE, enemy=1, effects=2, src=(), tgt=())
SETS = {
    'enemy': W,
    'other': dict(W, enemy=0),
    'enemy-no-effect': dict(W, effects=0),
    'not-a-sprite': dict(W, kind=pm.STATIC),
    'no-source': dict(W, src=(pm.BAD,)),
    'no-target': dict(W, tgt=(pm.BAD,)),
    'busy': dict(W, src=(pm.SHARED, pm.DENIED, pm.SUCCESS), tgt=(pm.DENIED, pm.SHARED, pm.SUCCESS)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    source, target = k.object(3), k.object(4, inp['kind'])
    k.rcs = {3: list(inp['src']), 4: list(inp['tgt'])}
    k.set('m_sourceId', 'i', 3)
    k.set('m_targetId', 'i', 4)
    effects = [k.alloc(0x100) for _ in range(inp['effects'])]
    save = k.at('CGameEffect', 'm_savingThrow', 0x3C)
    for e in effects:
        k.w32(e + save, 0x5A5A)
    k.set('m_effectList', '4I', 0, *k.ptr_list(effects))
    k.stubs('GetShare', 'BaseDeliver', 'IsFriend', 'IsEnemy', 'ReleaseShare',
            BaseDeliver=lambda m, a: (0, [k.r32(e + save) for e in effects]),
            IsFriend=lambda m, a: (0, None),
            IsEnemy=lambda m, a: (inp['enemy'], [a == [source, target]]))
    # Every set that arrives at the releases has a sprite source (the gate),
    # so the exe keeps both shares there and only ours releases — mask the
    # known divergence (see docstring) in all of them.
    if pm.BAD not in inp['tgt'] + inp['src']:
        k.stubs('ReleaseShare', ReleaseShare=k._helper)
    return k.m
