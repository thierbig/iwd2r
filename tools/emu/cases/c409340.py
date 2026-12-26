"""0x409340 CMessageSetTrigger::GetMsgSubType() -> BYTE.

Constant getter: the exe returns 0x34, ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_TRIGGER (src/CMessage.cpp:247
= 52).  Each side's constant comes from its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe extent 0x62 (src/CMessage.h:
0x0C + the exe CAITrigger's 0x56).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSetTrigger::GetMsgSubType',
    'short': 'CMessageSetTrigger-GetMsgSubType',
    'exe': 0x409340,
    'ours': 'CMessageSetTrigger::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x62)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x62, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
