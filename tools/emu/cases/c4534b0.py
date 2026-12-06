"""0x4534B0 CMessageSaveGame::GetMsgSubType(this) -- subtype byte 111.

Evidence docs/evidence/4534B0.md: `mov al,ds:0x84cf46; ret` (objdump
0x4534b0: a0 46 cf 84 00 / c3) -- the VC6 build loads the subtype
constant from .rdata; 0x84CF46 holds 0x6F = 111 =
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_SAVE_GAME, between
MSG_SUBTYPE_CMESSAGE_SET_AREA_REST_ENCOUNTER (0x84CF45) and 0x84CF47.
No field is read and ECX is untouched; ours returns the matching
constant.  returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageSaveGame::GetMsgSubType',
    'short': 'CMessageSaveGame::GetMsgSubType',
    'exe': 0x4534B0,
    'ours': '?GetMsgSubType@CMessageSaveGame@@UAEEXZ',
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
