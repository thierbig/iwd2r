"""0x405210 CMessageAddAction::GetMsgSubType() -> BYTE.

Constant getter: the exe returns its image byte for
MSG_SUBTYPE_CMESSAGE_ADD_ACTION, ours returns the matching static const
from the CBaldurMessage constant table (src/CMessage.cpp:94 = 0).  Each
side reads its own image, so there is no fixture -- the comparison
surface is the u8 return alone.  `this` is never touched (virtual call
site passes it, the body ignores it); this_size is the exe's real
CMessageAddAction extent per src/CMessage.h (vtable 0x847B24, 0xDC
bytes).  Single arm -- no inputs.
"""

CASE = {
    'name': 'CMessageAddAction::GetMsgSubType',
    'short': 'CMessageAddAction-GetMsgSubType',
    'exe': 0x405210,
    'ours': 'CMessageAddAction::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageAddAction',
    'this_size': 0xDC,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xDC)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0xDC, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}
