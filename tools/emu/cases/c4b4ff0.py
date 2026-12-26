"""0x4b4ff0 CMessageAnimationChange::GetMsgSubType(this) -- subtype byte
for the animation-change message.

Evidence docs/evidence/4B4FF0.md: `mov al, 3; ret` -- image constant, no
field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ANIMATION_CHANGE.  Clone of c485a00 /
c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessageAnimationChange::GetMsgSubType',
    'short': 'CMessageAnimationChange::GetMsgSubType',
    'exe': 0x4b4ff0,
    'ours': 'CMessageAnimationChange::GetMsgSubType',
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
