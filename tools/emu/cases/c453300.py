"""0x453300 CMessageEndGame::GetMsgSubType(this) -- subtype byte 121.

Evidence docs/evidence/453300.md: `mov al,ds:0x84cf50; ret` -- the VC6
build loads the subtype constant from .rdata; 0x84CF50 holds 0x79 = 121
= CBaldurMessage::MSG_SUBTYPE_CMESSAGE_END_GAME (dumped from the
vanilla image).  No field is read and ECX is untouched; ours
(CMessage.cpp:28962) returns the matching constant.  returns 'u8' pins
the byte; one set.
"""

CASE = {
    'name': 'CMessageEndGame::GetMsgSubType',
    'short': 'CMessageEndGame::GetMsgSubType',
    'exe': 0x453300,
    'ours': '?GetMsgSubType@CMessageEndGame@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xEA,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xEA)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0xEA, [])


SETS = {
    'set1-const': dict(),
}
