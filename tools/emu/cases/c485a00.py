"""0x485a00 CMessageSetCommandPause::GetMsgSubType(this) -- subtype byte for
the set-command-pause message.

Evidence docs/evidence/485A00.md: `mov al, 0x27; ret` -- the VC6 build
returns the subtype constant from the image (one folded body per message
class); no field is read and ECX is untouched.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SET_COMMAND_PAUSE constant.  returns
'u8' pins the byte; one set.  Shape is c4ad380 (CMessage89::GetMsgSubType).
"""

CASE = {
    'name': 'CMessageSetCommandPause::GetMsgSubType',
    'short': 'CMessageSetCommandPause::GetMsgSubType',
    'exe': 0x485a00,
    'ours': 'CMessageSetCommandPause::GetMsgSubType',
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
