"""0x4b34e0 CMessageDropPath::GetMsgSubType(this) -- subtype byte for the
drop-path message.

Evidence docs/evidence/4B34E0.md: `mov al, 0x14; ret` -- image constant,
no field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DROP_PATH.  Clone of c485a00 /
c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessageDropPath::GetMsgSubType',
    'short': 'CMessageDropPath::GetMsgSubType',
    'exe': 0x4b34e0,
    'ours': 'CMessageDropPath::GetMsgSubType',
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
