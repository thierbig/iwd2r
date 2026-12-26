"""0x4FA060 CMessageClearGroupSlot::UnmarshalMessage -- read the 2-byte
slot number past the 3-byte spec header.

The exe UnmarshalMessage (listing /tmp/t183/4FA060.txt): NULL assert on
pData never fires; cnt = SPEC_MSG_HEADER_LENGTH read as a WORD from the
image cell 0x85E670 (== 3 in BOTH .data images -- asserted, never
planted, c42aba0 precedent); m_slotNum = WORD [pData + 3] stored to
[this+0xC]; cnt += 2; the cnt == dwSize assert is dead (always 5 == 5);
return TRUE.  No Find / chitin / stubs at all -- the only call is the
never-firing UtilAssert.  Exe assert lines 0x195a/0x1962 == ours'
__LINE__ 6490/6498.

Fixture: the wire is 6 preseeded bytes (3 header + 2 payload + slack)
so a wrong cnt or a one-sided store can not hide; `this` carries a
sentinel at the live-PDB m_slotNum offset (exe literal 0xC) so the
store must be observed.  dwSize is passed by value as 5.  Exe `ret 8`.
"""
import struct

CASE = {
    'name': 'CMessageClearGroupSlot::UnmarshalMessage',
    'short': 'CMessageClearGroupSlot::UnmarshalMessage',
    'exe': 0x4FA060,
    'ours': 'CMessageClearGroupSlot::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageClearGroupSlot',
    'this_size': 0x10,
    'members': ('m_slotNum',),
    'field_mapped': True,
    'extra': {},
    'strings': [],
    'returns': 'u32',
    'sets': ['plain', 'slot-extreme', 'header-vary'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    wire = blk_alloc(6)
    dwsize = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', wire, 6, 'ref'), ('dwSize', dwsize, 4, 'val')])

    # Message blob = `this`: vt dummy, sentinel at the live m_slotNum
    # offset so the store must land to match.
    off = ctx['off'][side]
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_slotNum'], struct.pack('<H', 0x1111))

    # Wire: 3-byte spec header (varies per set -- only its LENGTH is
    # semantic, and that comes from the image cell), slot at +3, one
    # slack byte preseeded so an overshooting read shows up.
    m.uc.mem_write(wire, inp['hdr'] + struct.pack('<H', inp['slot'])
                   + b'\xBE')

    m.uc.mem_write(dwsize, struct.pack('<I', 5))

    return m


W = dict(slot=0x1234, hdr=b'\x5A\xA5\x00')

SETS = {
    # Straight path: m_slotNum = 0x1234, return TRUE.
    'plain': dict(W),
    # Extreme SHORT payload.
    'slot-extreme': dict(W, slot=0xFFFF),
    # Different header bytes: proves the skip is over the LENGTH cell,
    # not over baked-in payload values.
    'header-vary': dict(W, hdr=b'\x00\xFF\x42'),
}
