"""0x4f5b10 CMessageLoadDialog::GetMsgSubType(this) -- subtype byte for the load-dialog (begin a dialog branch).

Evidence docs/evidence/4F5B10.md: `mov al, ds:0x84cf28; ret` -- the
VC6 build loads the subtype constant from .rdata (one folded body per
message class); no field is read and ECX is untouched.  Ours returns the
matching CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessageLoadDialog::GetMsgSubType',
    'short': 'CMessageLoadDialog::GetMsgSubType',
    'exe': 0x4f5b10,
    'ours': '?GetMsgSubType@CMessageLoadDialog@@UAEEXZ',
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
