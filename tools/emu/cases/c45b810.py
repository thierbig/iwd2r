"""0x45B810 CMessageSetLastObject::GetMsgSubType(this) -- subtype byte 0x2F.

Evidence docs/evidence/45B810.md: `return 0x2f`.  Ours (CMessage.cpp:18239)
returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_LAST_OBJECT = 47
(CMessage.cpp:250).  Same shape as c4533c0 (CMessageAddEffect::GetMsgSubType):
thiscall, no field reads, ECX untouched; returns 'u8' pins the byte.  One set.
"""

CASE = {
    'name': 'CMessageSetLastObject::GetMsgSubType',
    'short': 'CMessageSetLastObject::GetMsgSubType',
    'exe': 0x45B810,
    'ours': '?GetMsgSubType@CMessageSetLastObject@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x4C,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x4C)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x4C, [])


SETS = {
    'set1-const': dict(),
}
