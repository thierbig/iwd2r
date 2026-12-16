"""0x4F69A0 CMessage84::GetMsgSubType(this) -- subtype byte for message 84.

Evidence docs/evidence/4F69A0.md: `mov al, byte ptr [0x84CF2B]; ret` --
the subtype constant byte 84 from .rdata.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_84.  returns 'u8' pins the byte;
one set.
"""

CASE = {
    'name': 'CMessage84::GetMsgSubType',
    'short': 'CMessage84::GetMsgSubType',
    'exe': 0x4F69A0,
    'ours': '?GetMsgSubType@CMessage84@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
