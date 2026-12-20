"""0x40A0F0 CMessageStartFollow::GetMsgSubType() -> BYTE.

Constant getter: the exe returns 0x3a, ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_START_FOLLOW (src/CMessage.cpp:265
= 58).  Each side's constant comes from its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe extent 0x24 (CMessage's 0x0C +
CString 0x4 + CPoint 0x8 + CPoint 0x8 + BYTE).  Single arm -- no
inputs.
"""

CASE = {
    'name': 'CMessageStartFollow::GetMsgSubType',
    'short': 'CMessageStartFollow-GetMsgSubType',
    'exe': 0x40A0F0,
    'ours': 'CMessageStartFollow::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageStartFollow',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
