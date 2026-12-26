"""Case 0x45B700 -- CGameDoor::sub_45B700().

Exe disasm 0x45B700: `return m_dwFlags & 1` (dword at +0x5C4).
Ours src/CGameDoor.cpp:1207 returns m_dwFlags & 0x1. returns 'u32' pins
EAX (exe returns 0 or 1).
"""
import struct

CASE = {
    'name': 'CGameDoor::sub_45B700',
    'short': 'CGameDoor::sub_45B700',
    'exe': 0x45B700,
    'ours': '?sub_45B700@CGameDoor@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x70E,
    'members': ('m_dwFlags',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(flags=0x00000000),
    'one': dict(flags=0x00000001),
    'two': dict(flags=0x00000002),
    'three': dict(flags=0x00000003),
    'all-ones': dict(flags=0xFFFFFFFF),
    'even-ffff': dict(flags=0xFFFFFFFE),
    'bit8': dict(flags=0x00000100),
    'bit1-high': dict(flags=0x80000000),
}
