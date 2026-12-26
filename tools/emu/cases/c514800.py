"""0x514800 CMessageWeaponImmumityUpdate::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x66 for the
WEAPON_IMMUNITIES_UPDATE subtype (docs/evidence/514800.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_WEAPON_IMMUNITIES_UPDATE from the
constant table (src/CMessage.cpp:27925).  Each side reads its own image,
so there is no fixture -- the comparison surface is the u8 return alone.
`this` is never touched; this_size is the exe's real
CMessageWeaponImmumityUpdate extent (src/CMessage.h:2385, CMessage base
plus BYTE members).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::GetMsgSubType',
    'short': 'CMessageWeaponImmumityUpdate-GetMsgSubType',
    'exe': 0x514800,
    'ours': 'CMessageWeaponImmumityUpdate::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageWeaponImmumityUpdate',
    'this_size': 0x10,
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
