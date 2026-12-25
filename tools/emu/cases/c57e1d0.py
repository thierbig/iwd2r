"""0x57E1D0 CProjectile85112C::DeliverEffects: with a sprite for a target every
effect gets the saving throw 8 against an enemy of the source and 0 otherwise,
then CProjectile::DeliverEffects.

Kept divergence: with a sprite target the original never gives its two shares
back; ours always does, so ReleaseShare is left out of the comparison in those
sets (inline_ok)."""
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
    if inp['kind'] == pm.SPRITE and pm.BAD not in inp['tgt'] + inp['src']:
        k.stubs('ReleaseShare', ReleaseShare=k._helper)
    return k.m
