"""0x4F9FD0 CMessageClearGroupSlot::MarshalMessage -- emit the 2-byte
slot-number wire image.

The exe MarshalMessage (listing /tmp/t183/4F9FD0.txt): NULL assert on
pData/dwSize never fires (fixture plants both non-NULL), *dwSize = 2,
STATICBUFFER assert (dword global 0x8ABE0C >= 2, planted 0x4000 --
ours' STATICBUFFERSIZE is a compile-time constant in CMessage.cpp),
then stores m_slotNum [this+0xC] as a WORD through *pData; the
trailing cnt == *dwSize assert is dead (always 2 == 2).  No share /
chitin seam and no calls other than the never-firing UtilAssert, so
the case needs no stubs.  UtilAssert exe lines 0x192c/0x1931/0x1942 ==
ours' __LINE__ 6444/6449/6466.

Fixture: `this` is read-only scratch (m_slotNum planted per side at
the live PDB offset for ours, exe literal 0xC); the wire buffer and
*dwSize are compared blk cells, buffer preseeded so a one-sided store
can not hide behind zeros.  Exe `ret 8` -- callee pops both stack
args.
"""
import struct

CASE = {
    'name': 'CMessageClearGroupSlot::MarshalMessage',
    'short': 'CMessageClearGroupSlot::MarshalMessage',
    'exe': 0x4F9FD0,
    'ours': 'CMessageClearGroupSlot::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageClearGroupSlot',
    'this_size': 0x10,
    'members': ('m_slotNum',),
    'field_mapped': True,
    'extra': {},
    'strings': [],
    'returns': 'void',
    'sets': ['plain', 'slot-zero', 'slot-extreme'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(4)
    dwsize_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])

    # Message blob = `this`: vt dummy, m_slotNum +0xC (per-side live
    # offset; identical layout both images).
    off = ctx['off'][side]
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_slotNum'], struct.pack('<H', inp['slot']))

    # *pData = buf; *dwSize starts 0; wire buffer preseeded so a
    # one-sided store can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, struct.pack('<HH', 0xBEEF, 0xBEEF))

    if side == 'orig':
        # Exe STATICBUFFER global (ours: compile-time constant).
        m.uc.mem_write(0x8ABE0C, struct.pack('<I', 0x4000))

    return m


W = dict(slot=5)

SETS = {
    # Straight path: *dwSize = 2, buf word 0 = m_slotNum, word 1 keeps
    # its preseed.
    'plain': dict(W),
    # Zero slot number (a real in-game slot index).
    'slot-zero': dict(W, slot=0),
    # Extreme SHORT: every bit of the payload must survive the trip.
    'slot-extreme': dict(W, slot=0xFFFF),
}
