"""0x4D2D20 CUIPanel::sub_4D2D20() -> BOOL.

Exe: with bit 0 of m_wFlags (+0x3c) set it clears that bit, sets +0x112 to 1
and returns TRUE (0x4D2D2A); otherwise it returns FALSE and stores nothing.
The whole object is compared, planted as 0xEE.
"""
import struct

CASE = {
    'name': 'CUIPanel::sub_4D2D20',
    'short': 'sub_4D2D20',
    'exe': 0x4D2D20,
    'ours': ('map', '?sub_4D2D20@CUIPanel@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x12A)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x12A, [])
    m.uc.mem_write(this, b'\xEE' * 0x12A)
    m.uc.mem_write(this + 0x3C, struct.pack('<H', inp['flags']))
    return m


SETS = {'flags-%04x' % v: {'flags': v} for v in (0, 1, 2, 3, 0x8001, 0xFFFE, 0xFFFF)}
