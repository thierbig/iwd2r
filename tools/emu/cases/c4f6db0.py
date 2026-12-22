"""0x4F6DB0 CMessage103::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x67 for the 103
subtype (docs/evidence/4F6DB0.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_103 from the constant table
(src/CMessage.cpp:28223).  Each side reads its own image, so there is no
fixture -- the comparison surface is the u8 return alone.  `this` is
never touched; this_size is the exe's real CMessage103 extent (0x16,
sibling ctor case c4f6d80).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessage103::GetMsgSubType',
    'short': 'CMessage103-GetMsgSubType',
    'exe': 0x4F6DB0,
    'ours': 'CMessage103::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessage103',
    'this_size': 0x16,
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
