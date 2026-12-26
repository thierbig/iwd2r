"""0x4FB480 CMessageContainerItems::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x0D for the
CONTAINER_ITEMS subtype (docs/evidence/4FB480.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_CONTAINER_ITEMS from the constant
table (src/CMessage.cpp:12798).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageContainerItems
extent (0x20, sibling ctor case c4fb500).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageContainerItems::GetMsgSubType',
    'short': 'CMessageContainerItems-GetMsgSubType',
    'exe': 0x4FB480,
    'ours': 'CMessageContainerItems::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x20,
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
