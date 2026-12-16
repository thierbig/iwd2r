"""0x5009B0 CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType(this) -- subtype byte for the secondary-projectile hit message.

Evidence docs/evidence/5009B0.md: `mov al, byte ptr [0x84CF4A]; ret` --
the subtype constant 115
(MSG_SUBTYPE_CMESSAGE_SPELL_HIT_EFFECT_SECONDARY_PROJECTILE) from
.rdata, the class's own vtable slot 0x0C body.  Ours returns the
matching constant.  returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType',
    'short': 'CMessageSpellHitEffectSecondaryProjectile::GetMsgSubType',
    'exe': 0x5009B0,
    'ours': '?GetMsgSubType@CMessageSpellHitEffectSecondaryProjectile@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
