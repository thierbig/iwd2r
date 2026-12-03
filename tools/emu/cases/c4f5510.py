"""0x4f5510 CMessageEnterDialogMode::GetMsgSubType(this) -- subtype byte for the enter-dialog-mode (switch the UI to dialog state).

Evidence docs/evidence/4F5510.md: `mov al, ds:0x84cf20; ret` -- the
VC6 build loads the subtype constant from .rdata (one folded body per
message class); no field is read and ECX is untouched.  Ours returns the
matching CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessageEnterDialogMode::GetMsgSubType',
    'short': 'CMessageEnterDialogMode::GetMsgSubType',
    'exe': 0x4f5510,
    'ours': '?GetMsgSubType@CMessageEnterDialogMode@@UAEEXZ',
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
