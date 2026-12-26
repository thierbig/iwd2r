"""0x466F70 CMessageSetForceActionPick::GetMsgSubType(this) -- subtype byte for the forced action-pick request message.

Evidence docs/evidence/466F70.md: decompile `return 0x2b;` --
the VC6 build folds one getter per message class; no field is read
and ECX is untouched.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the byte;
one set.  Shape clone of c463280/c45bd10.
"""

CASE = {
    'name': 'CMessageSetForceActionPick::GetMsgSubType',
    'short': 'CMessageSetForceActionPick::GetMsgSubType',
    'exe': 0x466F70,
    'ours': '?GetMsgSubType@CMessageSetForceActionPick@@UAEEXZ',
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
