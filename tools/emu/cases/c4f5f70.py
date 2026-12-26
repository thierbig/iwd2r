"""0x4F5F70 CMessageSetHappiness::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x2C for the
SET_HAPPINESS subtype (docs/evidence/4F5F70.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_HAPPINESS from the constant
table (src/CMessage.cpp:17770).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageSetHappiness
extent (0x10, sibling ctor case c4f5f40).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSetHappiness::GetMsgSubType',
    'short': 'CMessageSetHappiness-GetMsgSubType',
    'exe': 0x4F5F70,
    'ours': 'CMessageSetHappiness::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSetHappiness',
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
