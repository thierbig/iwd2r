"""0x4F6DF0 CMessage120::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x78 for the 120
subtype (docs/evidence/4F6DF0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_120 from the constant table
(src/CMessage.cpp:28365).  Each side reads its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe's real CMessage120 extent (0x14,
sibling ctor case c4f6dc0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessage120::GetMsgSubType',
    'short': 'CMessage120-GetMsgSubType',
    'exe': 0x4F6DF0,
    'ours': 'CMessage120::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessage120',
    'this_size': 0x14,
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
