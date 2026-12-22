"""0x4F6660 CMessageStoreAddItem::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x4E for the
STORE_ADD_ITEM subtype (docs/evidence/4F6660.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_STORE_ADD_ITEM from the constant
table (src/CMessage.cpp:24914).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageStoreAddItem
extent (0x28, sibling MarshalMessage case c50fed0).  Single arm -- no
inputs.
"""

CASE = {
    'name': 'CMessageStoreAddItem::GetMsgSubType',
    'short': 'CMessageStoreAddItem-GetMsgSubType',
    'exe': 0x4F6660,
    'ours': 'CMessageStoreAddItem::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreAddItem',
    'this_size': 0x28,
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
