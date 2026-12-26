"""0x4ad360 CMessageSpriteDeath::GetMsgSubType(this) -- subtype byte for
the sprite-death message.

Evidence docs/evidence/4AD360.md: `mov al, 0x36; ret` -- image constant,
no field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SPRITE_DEATH.  Clone of c485a00 /
c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessageSpriteDeath::GetMsgSubType',
    'short': 'CMessageSpriteDeath::GetMsgSubType',
    'exe': 0x4ad360,
    'ours': 'CMessageSpriteDeath::GetMsgSubType',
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
