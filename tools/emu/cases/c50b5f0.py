"""0x50B5F0 CMessageSpriteEquipment::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x37 for the
SPRITE_EQUIPMENT subtype (docs/evidence/50B5F0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_EQUIPMENT from the constant
table (src/CMessage.cpp:19759).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageSpriteEquipment
extent (0xE4, sibling MarshalMessage case c50b510).  Single arm -- no
inputs.
"""

CASE = {
    'name': 'CMessageSpriteEquipment::GetMsgSubType',
    'short': 'CMessageSpriteEquipment-GetMsgSubType',
    'exe': 0x50B5F0,
    'ours': 'CMessageSpriteEquipment::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteEquipment',
    'this_size': 0xE4,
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
