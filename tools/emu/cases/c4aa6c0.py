"""0x4aa6c0 CMessageVisualEffect::GetMsgSubType(this) -- subtype byte for
the visual-effect message.

Evidence docs/evidence/4AA6C0.md: `mov al, 0x43; ret` -- image constant,
no field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISUAL_EFFECT.  Clone of c485a00 /
c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessageVisualEffect::GetMsgSubType',
    'short': 'CMessageVisualEffect::GetMsgSubType',
    'exe': 0x4aa6c0,
    'ours': 'CMessageVisualEffect::GetMsgSubType',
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
