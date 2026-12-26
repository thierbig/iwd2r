"""0x4678F0 CMessageFadeColor::GetMsgSubType(this) -- subtype byte for the screen fade color message.

Evidence docs/evidence/4678F0.md: decompile `return 0x49;` --
the VC6 build folds one getter per message class; no field is read
and ECX is untouched.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the byte;
one set.  Shape clone of c463280/c45bd10.
"""

CASE = {
    'name': 'CMessageFadeColor::GetMsgSubType',
    'short': 'CMessageFadeColor::GetMsgSubType',
    'exe': 0x4678F0,
    'ours': '?GetMsgSubType@CMessageFadeColor@@UAEEXZ',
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
