"""0x43E180 CMessageDisplayTextRef::GetMsgSubType(this) -- subtype byte 17.

Evidence docs/evidence/43E180.md: `mov al,ds:0x84cee8; ret` -- the VC6
build loads the subtype constant from .rdata; 0x84CEE8 holds 0x11 = 17
= CBaldurMessage::MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXTREF (dumped from the
vanilla image; between 0x84CED7 used by CMessageDisplayText and
CMessageDisplayTextRef's neighbours in the subtype table).  No field is
read and ECX is untouched; ours (CMessage.cpp:13597) returns the
matching constant.  returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageDisplayTextRef::GetMsgSubType',
    'short': 'CMessageDisplayTextRef::GetMsgSubType',
    'exe': 0x43E180,
    'ours': '?GetMsgSubType@CMessageDisplayTextRef@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])


SETS = {
    'set1-const': dict(),
}
