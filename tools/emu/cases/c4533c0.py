"""0x4533C0 CMessageAddEffect::GetMsgSubType(this) -- subtype byte 1.

Evidence docs/evidence/4533C0.md: `mov al,ds:0x84ced8; ret` -- the VC6
build loads the subtype constant from .rdata; 0x84CED8 holds 0x01 = 1
= CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_EFFECT (dumped from the
vanilla image).  No field is read and ECX is untouched; ours
(CMessage.cpp:11245) returns the matching constant.  returns 'u8'
pins the byte; one set.
"""

CASE = {
    'name': 'CMessageAddEffect::GetMsgSubType',
    'short': 'CMessageAddEffect::GetMsgSubType',
    'exe': 0x4533C0,
    'ours': '?GetMsgSubType@CMessageAddEffect@@UAEEXZ',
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
