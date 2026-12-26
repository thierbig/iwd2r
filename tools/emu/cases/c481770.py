"""Case 0x481770 -- CGameContainer::SetTrapDetected(WORD state).

Exe disasm 0x481770: `mov ax,[esp+4]; mov [ecx+0x898],ax; ret 4`
(WORD at packed +0x898). Ours src/CGameContainer.cpp:1543 stores
m_trapDetected. Sets include high-junk DWORD arguments to pin that only
the WORD slot is consumed; whole this block starts 0x5A.
"""
import struct

CASE = {
    'name': 'CGameContainer::SetTrapDetected',
    'short': 'CGameContainer::SetTrapDetected',
    'exe': 0x481770,
    'ours': '?SetTrapDetected@CGameContainer@@QAEXG@Z',
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8EE,
    'members': ('m_trapDetected',),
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
                [('state', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_arg('state', 0, struct.pack('<I', inp['val'] & 0xFFFFFFFF))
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
