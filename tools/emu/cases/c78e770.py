"""0x78E770 CChitin::FlipFullScreenMode(BOOLEAN) -> BOOLEAN.

Exe: al = ([ecx+0xe1] (m_bFullscreen) == 0); store it to +0xe1 and to +0xe2
(m_nNextFullscreen); ret 4 with it in al.  The argument is not read.

Both stores land in the compared object state.
"""

import struct

CASE = {
    'name': 'CChitin::FlipFullScreenMode',
    'short': 'FlipFullScreenMode',
    'exe': 0x78E770,
    'ours': ('map', '?FlipFullScreenMode@CChitin@@UAEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': ('m_bFullscreen', 'm_nNextFullscreen'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('bSave', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', inp['save']))
    m.set_this(off['m_bFullscreen'], bytes([inp['full']]))
    m.set_this(off['m_nNextFullscreen'], bytes([inp['next']]))
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'to-window': {'full': 1, 'next': 1, 'save': 0},
    'to-fullscreen': {'full': 0, 'next': 0, 'save': 0},
    'next-differs': {'full': 1, 'next': 0, 'save': 1},
    'full-is-ff': {'full': 255, 'next': 7, 'save': 1},
    'full-is-two': {'full': 2, 'next': 0, 'save': 0},
    'from-window-save': {'full': 0, 'next': 5, 'save': 1},
}
