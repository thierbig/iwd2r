"""0x4ad370 CMessageVisibilityMapMove::GetMsgSubType(this) -- subtype byte
for the visibility-map-move message.

Evidence docs/evidence/4AD370.md: `mov al, 0x42; ret` -- image constant,
no field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_VISIBILITY_MAP_MOVE.  Clone of
c485a00 / c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessageVisibilityMapMove::GetMsgSubType',
    'short': 'CMessageVisibilityMapMove::GetMsgSubType',
    'exe': 0x4ad370,
    'ours': 'CMessageVisibilityMapMove::GetMsgSubType',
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
