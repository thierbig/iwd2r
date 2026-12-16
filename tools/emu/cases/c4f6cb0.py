"""0x4F6CB0 CMessageChapterDone::GetMsgSubType(this) -- subtype byte for the chapter-done message.

Evidence docs/evidence/4F6CB0.md: `mov al, byte ptr [0x84CF39]; ret` --
the subtype constant byte 98 (MSG_SUBTYPE_CMESSAGE_CHAPTER_DONE) from
.rdata.  Ours returns the matching constant.  returns 'u8' pins the
byte; one set.
"""

CASE = {
    'name': 'CMessageChapterDone::GetMsgSubType',
    'short': 'CMessageChapterDone::GetMsgSubType',
    'exe': 0x4F6CB0,
    'ours': '?GetMsgSubType@CMessageChapterDone@@UAEEXZ',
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
