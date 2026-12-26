"""0x4FD3D0 CMessageDoorStatus::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x13 for the
DOOR_STATUS subtype (docs/evidence/4FD3D0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_STATUS from the constant table
(src/CMessage.cpp:13980).  Each side reads its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe's real CMessageDoorStatus extent
(0x18, sibling MarshalMessage case c4fd3e0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageDoorStatus::GetMsgSubType',
    'short': 'CMessageDoorStatus-GetMsgSubType',
    'exe': 0x4FD3D0,
    'ours': 'CMessageDoorStatus::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageDoorStatus',
    'this_size': 0x18,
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
