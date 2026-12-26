"""0x5004C0 CMessageFireProjectile::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x1A for the
FIRE_PROJECTILE subtype (docs/evidence/5004C0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FIRE_PROJECTILE from the constant
table (src/CMessage.cpp:25480).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageFireProjectile
extent (0x24, sibling case c5006c0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageFireProjectile::GetMsgSubType',
    'short': 'CMessageFireProjectile-GetMsgSubType',
    'exe': 0x5004C0,
    'ours': 'CMessageFireProjectile::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageFireProjectile',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    return Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
