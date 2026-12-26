"""Case 0x481750 -- CGameContainer::SetFlags(DWORD dwFlags).

Exe disasm 0x481750: `mov eax,[esp+4]; mov [ecx+0x88E],eax; ret 4`
(m_dwFlags at packed offset +0x88E). Ours src/CGameContainer.cpp:1531
stores m_dwFlags; offset resolved live from the build PDB. The whole
0x8EE this block starts 0x5A so any stray store shows up in state.
"""
import struct

CASE = {
    'name': 'CGameContainer::SetFlags',
    'short': 'CGameContainer::SetFlags',
    'exe': 0x481750,
    'ours': '?SetFlags@CGameContainer@@QAEXI@Z',
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8EE,
    'members': ('m_dwFlags',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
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
