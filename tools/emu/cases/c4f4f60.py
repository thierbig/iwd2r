"""0x4F4F60 CBaldurMessage::GetDialogReplyReturned(this) -- whether the
dialog engine already took this message's reply.

Evidence docs/evidence/4F4F60.md: `mov al,[ecx+0xD4]; ret` -- BYTE load
of m_bDialogReplyReturned (/* 00D4 */, src/CMessage.h:520, class
CBaldurMessage).  Ours is the identical load; returns 'u8' pins only the
low byte.  Sets cover 0, 1, and 0xFF (a stored 0xFF must read back 0xFF,
not be folded to a clean boolean).
"""

import struct

CASE = {
    'name': 'CBaldurMessage::GetDialogReplyReturned',
    'short': 'BaldurMessage::GetDialogReplyReturned',
    'exe': 0x4F4F60,
    'ours': '?GetDialogReplyReturned@CBaldurMessage@@QAEEXZ',
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x110,
    'members': ('m_bDialogReplyReturned',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x110)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x110, [])
    m.set_this(ctx['off'][side]['m_bDialogReplyReturned'],
               struct.pack('<B', inp['m_bDialogReplyReturned']))
    return m


SETS = {
    'set1-zero':  dict(m_bDialogReplyReturned=0),
    'set2-one':   dict(m_bDialogReplyReturned=1),
    'set3-ff':    dict(m_bDialogReplyReturned=0xFF),
}
