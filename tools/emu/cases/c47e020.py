"""0x47E020 CMessageStoreRemoveItem::GetMsgSubType(this) -- subtype byte for the item removed from a store message.

Evidence docs/evidence/47E020.md: decompile `return 0x4f;` --
the VC6 build folds one getter per message class; no field is read
and ECX is untouched.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the byte;
one set.  Shape clone of c463280/c45bd10.
"""

CASE = {
    'name': 'CMessageStoreRemoveItem::GetMsgSubType',
    'short': 'CMessageStoreRemoveItem::GetMsgSubType',
    'exe': 0x47E020,
    'ours': '?GetMsgSubType@CMessageStoreRemoveItem@@UAEEXZ',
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
