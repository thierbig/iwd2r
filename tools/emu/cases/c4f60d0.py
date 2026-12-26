"""0x4F60D0 CMessageSetNumTimesTalkedTo::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x30 for the
SET_NUM_TIMES_TALKED_TO subtype (docs/evidence/4F60D0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_NUM_TIMES_TALKED_TO from the
constant table (src/CMessage.cpp:18541).  Each side reads its own image,
so there is no fixture -- the comparison surface is the u8 return alone.
`this` is never touched; this_size is the exe's real
CMessageSetNumTimesTalkedTo extent (0x10 = CMessage 0xC + LONG, sibling
case c507ed0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSetNumTimesTalkedTo::GetMsgSubType',
    'short': 'CMessageSetNumTimesTalkedTo-GetMsgSubType',
    'exe': 0x4F60D0,
    'ours': 'CMessageSetNumTimesTalkedTo::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSetNumTimesTalkedTo',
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
