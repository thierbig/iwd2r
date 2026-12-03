"""0x4844c0 CMessagePickedDialogResponse::GetMsgSubType(this) -- subtype byte for the picked-dialog-response (the player picked a dialog option).

Evidence docs/evidence/4844C0.md: `mov al, ds:0x84cf48; ret` -- the
VC6 build loads the subtype constant from .rdata (one folded body per
message class); no field is read and ECX is untouched.  Ours returns the
matching CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessagePickedDialogResponse::GetMsgSubType',
    'short': 'CMessagePickedDialogResponse::GetMsgSubType',
    'exe': 0x4844c0,
    'ours': '?GetMsgSubType@CMessagePickedDialogResponse@@UAEEXZ',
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
