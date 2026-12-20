"""0x579B30 CProjectile850D54::DeliverEffects() -- the puff projectile's
effects hook (vtable 0x850D54 +0x78, evidence docs/evidence/579B30.md).

The exe body is exactly `579b30: jmp 0x52a1a0` -- a tail jump to
CProjectile::DeliverEffects, so the puff carries no effects of its own
(the docstring of c57a670 covers the cone's overriding version).  Ours
(src/CProjectileSingleTarget.cpp:850) spells the same thing as a
qualified call `CProjectile::DeliverEffects();` -- the compiler still
emits a direct call to the base body, so both sides reach the base with
the same `this` and pop nothing.  The base body is stubbed on both
sides with a no-op ret (its behaviour is 0x52A1A0's own row, not this
one); nothing is read, nothing stored, no branches, so one set drives
the whole function.

This call IS the vtable slot's target, but the case enters through the
function body (not through a planted vtable), so no vtable is planted.
"""

CASE = {
    'name': 'CProjectile850D54::DeliverEffects',
    'short': 'Puff850D54::DeliverEffects',
    'exe': 0x579B30,
    'ours': ('map', '?DeliverEffects@CProjectile850D54@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850D54',
    'this_size': 0x360,
    'members': (),
    'field_mapped': False,
    'extra': {
        'base_orig': 0x52A1A0,
        'base_ours': ('map', '?DeliverEffects@CProjectile@@UAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'A-default': dict(),
}
