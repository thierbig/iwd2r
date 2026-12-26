"""0x4F6030 CMessageSetLastAttacker::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte 0x2E for the
SET_LAST_ATTACKER subtype (docs/evidence/4F6030.md), ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_ATTACKER from the constant
table (src/CMessage.cpp:18046).  Each side reads its own image, so there
is no fixture -- the comparison surface is the u8 return alone.  `this`
is never touched; this_size is the exe's real CMessageSetLastAttacker
extent (0x48 = CMessage 0xC + CAIObjectType, sibling case c5075a0).
Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageSetLastAttacker::GetMsgSubType',
    'short': 'CMessageSetLastAttacker-GetMsgSubType',
    'exe': 0x4F6030,
    'ours': 'CMessageSetLastAttacker::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastAttacker',
    'this_size': 0x48,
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
