"""0x4D2D50 CUIPanel::sub_4D2D50() -> BOOL.

Exe: [ecx+0x112] zero returns 0; else or word [ecx+0x3c] (m_wFlags), 1, clear
+0x112 and return 1.

The panel's fields are compared after the run.
"""

import struct

CASE = {
    'name': 'CUIPanel::sub_4D2D50',
    'short': 'sub_4D2D50',
    'exe': 0x4D2D50,
    'ours': ('map', '?sub_4D2D50@CUIPanel@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12C,
    'members': ('field_112', 'm_wFlags'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x12C)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x12C, [])
    m.set_this(off['field_112'], struct.pack('<I', inp['pending']))
    m.set_this(off['m_wFlags'], struct.pack('<H', inp['flags']))
    return m


SETS = {
    'clear': {'pending': 0, 'flags': 0},
    'clear-flag-set': {'pending': 0, 'flags': 1},
    'pending': {'pending': 1, 'flags': 0},
    'pending-flags': {'pending': 256, 'flags': 65534},
    'pending-flag-set': {'pending': 4294967295, 'flags': 3},
}
