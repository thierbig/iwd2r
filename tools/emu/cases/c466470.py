"""0x466470 CMessageDoorOpen::GetMsgSubType(this) -- subtype byte for the door-open message.

Evidence docs/evidence/466470.md: same one-constant-getter shape as
0x4641F0 -- a subtype byte load from .rdata and a ret; no field is read.
Ours returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DOOR_OPEN.  returns
'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageDoorOpen::GetMsgSubType',
    'short': 'CMessageDoorOpen::GetMsgSubType',
    'exe': 0x466470,
    'ours': '?GetMsgSubType@CMessageDoorOpen@@UAEEXZ',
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
