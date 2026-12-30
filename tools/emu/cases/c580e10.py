"""0x580E10 CProjectile851554::OnArrival (each of Mordenkainen's Force Missiles,
SPWI422): a target immune to the projectile type gets the base arrival only.
Else the missile's effects step aside, one magic damage effect of the caster's
level is handed out by the target map, and the effects come back for the base
arrival.

10 sets. 'splash' (one effect of level 9), 'last-level-counts' (levels 3 and
12: the damage is the LAST effect's level), 'level-300' (300 keeps 44: the
level is read as a byte), 'high-level' (0x80 and 0xFF: the byte goes out
zero-extended; the argument slot is compared whole, 32 bits), 'no-effect' (an
empty list leaves the damage at 7), 'static' (a target that is not a sprite
is never asked for immunity), 'wide-type' (type 0x131 passes the byte compare
with 0x31), 'immune', 'no-target' (the first GetShare fails: nothing is
released and the base arrival is not called), 'no-source' (the second GetShare
fails after the list was emptied).

Kept divergence: ours frees the splash effect and, with no source, the
effects; the original leaks them (deletes are not compared).

Not compared: the order of the two AddTail loops as such (their helpers are
not recorded) -- the content of m_effectList is compared at Service and at the
base arrival instead. Not tested: the bodies of GetShare, ReleaseShare,
OnList, 0x585380, AddEffect2, Service, the base arrival, the list helpers and
the CString / CResRef code the original runs for the resource name (ours
assigns the literal directly, 0x70a250); the name itself is compared at
AddEffect2 as the raw 8 bytes."""
import lib_model
import projectile_model as pm

CASE = {
    'name': 'CProjectile851554::OnArrival',
    'short': 'splash damage by the target map, then the base arrival',
    'exe': 0x580E10,
    'ours': ('map', '?OnArrival@CProjectile851554@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile851554',
    'this_size': pm.THIS_SIZE,
    'members': ('m_sourceId', 'm_targetId', 'm_projectileType', 'm_effectList', 'm_targetMap'),
    'field_mapped': True,
    'extra': {
        **pm.extra('GetShare', 'ReleaseShare', 'ProjectileOnList', 'BaseOnArrival', 'DamageEffect', 'AddEffect2',
                   'MapService'),
        's_ctor_lit_orig': 0x7FCC88,
        's_dtor_orig': 0x7FCC1A,
        's_makeupper_orig': 0x7FD0F0,
    },
    'returns': 'void',
}

W = dict(kind=pm.SPRITE, immune=0, levels=(9,), src=(), tgt=())
SETS = {
    'splash': W,
    'last-level-counts': dict(W, levels=(3, 12)),
    'level-300': dict(W, levels=(300,)),
    'high-level': dict(W, levels=(0x80, 0xFF)),
    'no-effect': dict(W, levels=()),
    'static': dict(W, kind=pm.STATIC, immune=1),
    'wide-type': dict(W, kind=0x131),
    'immune': dict(W, immune=1),
    'no-target': dict(W, tgt=(pm.BAD,)),
    'no-source': dict(W, src=(pm.BAD,)),
}


def build(side, inp, pe, addrs, ctx):
    k = pm.Kit(CASE, side, pe, addrs, ctx)
    lib_model.Lib(k.m, side, addrs)
    immune = k.at('CDerivedStats', 'm_cImmunitiesProjectile', 0x188)
    source, target = k.object(3), k.object(4, inp['kind'], size=0x1400)
    stats = (0x920 if side == 'orig' else k.offs('CGameSprite')['m_derivedStats'])
    k.rcs = {3: list(inp['src']), 4: list(inp['tgt'])}
    k.set('m_sourceId', 'i', 3)
    k.set('m_targetId', 'i', 4)
    k.set('m_projectileType', 'H', 314)
    vt = k.vtable({0: ('Destroy', 1, k._helper), 4: ('Destroy', 1, k._helper)})
    effects = {}
    for level in inp['levels']:
        e = k.alloc(0x180)
        k.w32(e, vt)
        # the level is a BYTE member: plant the byte, not its neighbours
        k.m.uc.mem_write(e + k.at('CGameEffect', 'm_casterLevel', 0xC4), bytes([level & 0xFF]))
        effects[e] = 'effect %d' % level
    splash = k.alloc(0x180)
    k.w32(splash, vt)
    effects[splash] = 'splash'
    k.set('m_effectList', '4I', 0, *k.ptr_list([e for e in effects if e != splash]))
    lst = k.this + k.off['m_effectList']
    held = lambda: [effects.get(e) for e in k.walk(lst)]
    res = k.at('CGameEffect', 'm_sourceRes', 0x90)

    def add_effect(m, a):
        k.append(lst, [a[1]])
        return 0, [effects.get(a[1]), bytes(m.uc.mem_read(a[1] + res, 8))]

    k.set('m_targetMap', 'I', k.vtable({0: ('MapService', 0, lambda m, a: (0, held()))}))
    k.stubs('GetShare', 'ReleaseShare', 'ProjectileOnList', 'BaseOnArrival', 'DamageEffect', 'AddEffect2',
            'MapService',
            ProjectileOnList=lambda m, a: (inp['immune'], [a[0] == target + stats + immune, a[1]]),
            BaseOnArrival=lambda m, a: (0, held()),
            DamageEffect=lambda m, a: (splash, [a[0] == source] + a[1:6]),
            AddEffect2=add_effect,
            MapService=lambda m, a: (0, held()))
    return k.m
