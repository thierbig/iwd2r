"""0x4F6EE0 CMessageStoreMarkup::GetMsgSubType(this) -- subtype byte for the store-markup message.

Evidence docs/evidence/4F6EE0.md: `mov al, byte ptr [0x84CF43]; ret` --
the subtype constant 108 (MSG_SUBTYPE_CMESSAGE_STORE_MARKUP) from
.rdata.  Ours returns the matching constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessageStoreMarkup::GetMsgSubType',
    'short': 'CMessageStoreMarkup::GetMsgSubType',
    'exe': 0x4F6EE0,
    'ours': '?GetMsgSubType@CMessageStoreMarkup@@UAEEXZ',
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
