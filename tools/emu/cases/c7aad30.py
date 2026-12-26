"""Case 0x7AAD30 -- CSoundChannel::SetVolume(int nNewChannelVolume).

Exe disasm 0x7AAD30: if 0 <= arg <= 100 store m_nVolume [+8] =
m_nVolumeInit [+0xC] * arg / 100 (signed imul + truncating division by
100 via 0x51EB851F magic); otherwise no store; ret 4. Ours
src/CSoundChannel.cpp:35 matches. m_nVolume is preset 0x55 so rejected
volumes prove no store; init is varied incl. 0 and a negative sentinel
to pin truncation.
"""
import struct

CASE = {
    'name': 'CSoundChannel::SetVolume',
    'short': 'CSoundChannel::SetVolume',
    'exe': 0x7AAD30,
    'ours': '?SetVolume@CSoundChannel@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CSoundChannel',
    'this_size': 0x2C,
    'members': ('m_nVolume', 'm_nVolumeInit'),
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
                [('nNewChannelVolume', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nVolume'], struct.pack('<I', 0x55))
    m.set_this(off['m_nVolumeInit'],
               struct.pack('<I', inp['init'] & 0xFFFFFFFF))
    m.set_arg('nNewChannelVolume', 0,
              struct.pack('<I', inp['vol'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero-100': dict(vol=0, init=100),
    'fifty-100': dict(vol=50, init=100),
    'hundred-100': dict(vol=100, init=100),
    'fifty-55': dict(vol=50, init=55),
    'thirtythree-33': dict(vol=33, init=33),
    'one-1': dict(vol=1, init=1),
    'fifty-zero': dict(vol=50, init=0),
    'fifty-neg50': dict(vol=50, init=-50),
    'hundred-101-reject': dict(vol=101, init=100),
    'minus-one-reject': dict(vol=-1, init=100),
    'high-bit-reject': dict(vol=0x80000000, init=100),
}
