"""0x4f5340 CMessageColorChange::GetMsgSubType(this) -- subtype byte 0x9.

Evidence docs/evidence/4F5340.md: folded VC6 body loads the subtype constant
from .rdata; no field is read and ECX is untouched.  Ours returns the matching
CBaldurMessage::MSG_SUBTYPE_* constant (same one-set chassis as c4f5b10,
CMessageLoadDialog).  returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageColorChange::GetMsgSubType',
    'short': 'CMessageColorChange::GetMsgSubType',
    'exe': 0x4f5340,
    'ours': '?GetMsgSubType@CMessageColorChange@@UAEEXZ',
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
