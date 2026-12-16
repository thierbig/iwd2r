"""0x4F6890 CMessage83::GetMsgSubType(this) -- subtype byte for message 83.

Evidence docs/evidence/4F6890.md: `mov al, byte ptr [0x84CF2A]; ret` --
the subtype constant byte 83 from .rdata (the slot numbers the message
family).  Ours returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_83.
returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessage83::GetMsgSubType',
    'short': 'CMessage83::GetMsgSubType',
    'exe': 0x4F6890,
    'ours': '?GetMsgSubType@CMessage83@@UAEEXZ',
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
