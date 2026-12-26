"""0x4088B0 CMessageStopActions::GetMsgSubType() -> BYTE.

Constant getter: the exe returns 0x3c, ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STOP_ACTIONS (src/CMessage.cpp:271
= 60).  Each side's constant comes from its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe extent (no members beyond
CMessage's 0xC).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageStopActions::GetMsgSubType',
    'short': 'CMessageStopActions-GetMsgSubType',
    'exe': 0x4088B0,
    'ours': 'CMessageStopActions::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageStopActions',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0xC, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
