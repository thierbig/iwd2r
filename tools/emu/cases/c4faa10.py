"""0x4FAA10 CMessageColorUpdate::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x0B for the
COLOR_UPDATE subtype (docs/evidence/4FAA10.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_COLOR_UPDATE from the constant
table (src/CMessage.cpp:13034).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageColorUpdate extent
(0x100, sibling MarshalMessage case c4facf0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageColorUpdate::GetMsgSubType',
    'short': 'CMessageColorUpdate-GetMsgSubType',
    'exe': 0x4FAA10,
    'ours': 'CMessageColorUpdate::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageColorUpdate',
    'this_size': 0x100,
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
