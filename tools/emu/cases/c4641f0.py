"""0x4641F0 CMessageRemoveItem::GetMsgSubType(this) -- subtype byte for the remove-item message.

Evidence docs/evidence/4641F0.md: `mov al, byte ptr [0x84CEF9]; ret` --
the VC6 build loads the subtype constant from .rdata (one folded body per
message class); no field is read and ECX is untouched.  Ours returns the
matching CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessageRemoveItem::GetMsgSubType',
    'short': 'CMessageRemoveItem::GetMsgSubType',
    'exe': 0x4641F0,
    'ours': '?GetMsgSubType@CMessageRemoveItem@@UAEEXZ',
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
