"""0x4F62F0 CMessageSpriteUpdate::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x39 for the
SPRITE_UPDATE subtype (docs/evidence/4F62F0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_UPDATE from the constant
table (src/CMessage.cpp:20303).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageSpriteUpdate
extent (0x140, sibling MarshalMessage case c50d290).  Single arm -- no
inputs.
"""

CASE = {
    'name': 'CMessageSpriteUpdate::GetMsgSubType',
    'short': 'CMessageSpriteUpdate-GetMsgSubType',
    'exe': 0x4F62F0,
    'ours': 'CMessageSpriteUpdate::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteUpdate',
    'this_size': 0x140,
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
