"""Case 0x453150 -- CGameDoor::SetFlags(DWORD dwFlags).

Exe disasm 0x453150: `mov eax,[esp+4]; mov [ecx+0x5C4],eax; ret 4`.
Ours src/CGameDoor.cpp:1201 stores m_dwFlags; offset resolved live from
the build PDB. Writes are compared at +0x5C4, rest of this stays 0x5A.
"""
import struct

CASE = {
    'name': 'CGameDoor::SetFlags',
    'short': 'CGameDoor::SetFlags',
    'exe': 0x453150,
    'ours': '?SetFlags@CGameDoor@@QAEXI@Z',
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x70E,
    'members': ('m_dwFlags',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('dwFlags', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(flags=0x00000000),
    'one': dict(flags=0x00000001),
    'not-pickable': dict(flags=0x00000200),
    'all-ones': dict(flags=0xFFFFFFFF),
    'sign-bit': dict(flags=0x80000000),
    'low-word': dict(flags=0x0000FFFF),
    'high-word': dict(flags=0xFFFF0000),
}
