"""Case 0x453140 -- CGameDoor::GetFlags().

Exe disasm 0x453140: `mov eax,[ecx+0x5C4]; ret` (m_dwFlags).
Ours src/CGameDoor.cpp:1195 returns m_dwFlags; offset resolved live from
the build PDB (matches 0x5C4). returns 'u32' pins EAX.
"""
import struct

CASE = {
    'name': 'CGameDoor::GetFlags',
    'short': 'CGameDoor::GetFlags',
    'exe': 0x453140,
    'ours': '?GetFlags@CGameDoor@@QAEIXZ',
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
    'open-bit': dict(flags=0x00000001),
    'not-pickable': dict(flags=0x00000200),
    'all-ones': dict(flags=0xFFFFFFFF),
    'sign-bit': dict(flags=0x80000000),
    'pattern': dict(flags=0x12345678),
}
