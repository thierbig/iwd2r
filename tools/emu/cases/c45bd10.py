"""0x45BD10 CMessageInsertAction::GetMsgSubType(this) -- subtype byte for the insert-action message (an AI action inserted into a creature's action list).

Evidence docs/evidence/45BD10.md: decompile `return 0x1b;` -- the
VC6 build loads the subtype constant from .rdata (one folded body per
message class); no field is read and ECX is untouched.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_INSERT_ACTION.  returns 'u8'
pins the byte; one set.
"""

CASE = {
    'name': 'CMessageInsertAction::GetMsgSubType',
    'short': 'CMessageInsertAction::GetMsgSubType',
    'exe': 0x45BD10,
    'ours': '?GetMsgSubType@CMessageInsertAction@@UAEEXZ',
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
