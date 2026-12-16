"""0x4F6BB0 CMessage95::GetMsgSubType(this) -- subtype byte for message 95.

Evidence docs/evidence/4F6BB0.md: `mov al, byte ptr [0x84cf36]; ret` --
the subtype constant byte 95 from .rdata.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_* constant.  returns 'u8' pins the byte;
one set.
"""

CASE = {
    'name': 'CMessage95::GetMsgSubType',
    'short': 'CMessage95::GetMsgSubType',
    'exe': 0x4F6BB0,
    'ours': '?GetMsgSubType@CMessage95@@UAEEXZ',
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
