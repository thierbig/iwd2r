"""0x4F62E0 CMessageSpritePetrify::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x38 for the
SPRITE_PETRIFY subtype (docs/evidence/4F62E0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_PETRIFY from the constant
table (src/CMessage.cpp:20076).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageSpritePetrify
extent (0x10, sibling case c50be80).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSpritePetrify::GetMsgSubType',
    'short': 'CMessageSpritePetrify-GetMsgSubType',
    'exe': 0x4F62E0,
    'ours': 'CMessageSpritePetrify::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSpritePetrify',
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
