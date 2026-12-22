"""0x4F6140 CMessageSetPath::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x31 for the SET_PATH
subtype (docs/evidence/4F6140.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_PATH from the constant table
(src/CMessage.cpp:18723).  Each side reads its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe's real CMessageSetPath extent (0x24,
sibling ctor case c4f60e0).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSetPath::GetMsgSubType',
    'short': 'CMessageSetPath-GetMsgSubType',
    'exe': 0x4F6140,
    'ours': 'CMessageSetPath::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSetPath',
    'this_size': 0x24,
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
