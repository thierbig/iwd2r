"""Case 0x7AA710 -- CSound::SetRange(int nNewRange).

Exe disasm 0x7AA710: `if (arg > 0) m_nRange [+0x20] = arg; else
m_nRange = 1; ret 4`. Ours src/CSound.cpp:892 matches. Whole this starts
0x5A with m_nRange preset 0x55; sets cover zero, positive, negative,
and INT_MIN/INT_MAX; returns void.
"""
import struct

CASE = {
    'name': 'CSound::SetRange',
    'short': 'CSound::SetRange',
    'exe': 0x7AA710,
    'ours': '?SetRange@CSound@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CSound',
    'this_size': 0x64,
    'members': ('m_nRange',),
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
                [('nNewRange', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nRange'], struct.pack('<I', 0x55))
    m.set_arg('nNewRange', 0, struct.pack('<I', inp['range'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(range=0),
    'one': dict(range=1),
    'two': dict(range=2),
    'hundred': dict(range=100),
    'minus-one': dict(range=-1),
    'min-int': dict(range=-0x80000000),
    'max-int': dict(range=0x7FFFFFFF),
}
