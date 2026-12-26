"""0x48ac70 CMessagePlaySoundRef::GetMsgSubType(this) -- subtype byte for
the play-sound-ref message.

Evidence docs/evidence/48AC70.md: `mov al, 0x21; ret` -- image constant,
no field read.  Ours returns
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_PLAY_SOUND_REF.  Clone of
c485a00 / c4ad380; returns 'u8', one set.
"""

CASE = {
    'name': 'CMessagePlaySoundRef::GetMsgSubType',
    'short': 'CMessagePlaySoundRef::GetMsgSubType',
    'exe': 0x48ac70,
    'ours': 'CMessagePlaySoundRef::GetMsgSubType',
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
