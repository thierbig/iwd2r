"""0x4F6E40 CMessage107::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x6B for the 107
subtype (docs/evidence/4F6E40.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_107 from the constant table
(src/CMessage.cpp:28824).  Each side reads its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe's real CMessage107 extent (0x10,
sibling ctor case c4f6e20).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessage107::GetMsgSubType',
    'short': 'CMessage107-GetMsgSubType',
    'exe': 0x4F6E40,
    'ours': 'CMessage107::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessage107',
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
