"""Case 0x481760 -- CGameContainer::SetTrapActivated(WORD active).

Exe disasm 0x481760: `mov ax,[esp+4]; mov [ecx+0x896],ax; ret 4`
(WORD at packed +0x896). Ours src/CGameContainer.cpp:1537 stores
m_trapActivated. Sets include high-junk DWORD arguments to pin that only
the WORD slot is consumed; whole this block starts 0x5A.
"""
import struct

CASE = {
    'name': 'CGameContainer::SetTrapActivated',
    'short': 'CGameContainer::SetTrapActivated',
    'exe': 0x481760,
    'ours': '?SetTrapActivated@CGameContainer@@QAEXG@Z',
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8EE,
    'members': ('m_trapActivated',),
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
                [('active', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_arg('active', 0, struct.pack('<I', inp['val'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(val=0x00000000),
    'one': dict(val=0x00000001),
    'word-1234': dict(val=0x00001234),
    'word-ffff-junk': dict(val=0xDEADFFFF),
    'word-8000': dict(val=0x00008000),
    'junk-only': dict(val=0xABCD0000),
}
