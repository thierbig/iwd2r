"""Case 0x7AAD60 -- CSoundChannel::SetVolumeInit(int nNewChannelVolume).

Exe disasm 0x7AAD60: if 0 <= arg <= 100 store m_nVolumeInit [+0xC] = arg;
otherwise no store; ret 4. Ours src/CSoundChannel.cpp:44 matches.
0x5A-poisoned this with m_nVolumeInit preset 0x55; returns void.
"""
import struct

CASE = {
    'name': 'CSoundChannel::SetVolumeInit',
    'short': 'CSoundChannel::SetVolumeInit',
    'exe': 0x7AAD60,
    'ours': '?SetVolumeInit@CSoundChannel@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CSoundChannel',
    'this_size': 0x2C,
    'members': ('m_nVolumeInit',),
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
    m.set_this(off['m_nVolumeInit'], struct.pack('<I', 0x55))
    m.set_arg('nNewChannelVolume', 0,
              struct.pack('<I', inp['vol'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(vol=0),
    'one': dict(vol=1),
    'fifty': dict(vol=50),
    'hundred': dict(vol=100),
    'hundred-one-reject': dict(vol=101),
    'minus-one-reject': dict(vol=-1),
    'min-int-reject': dict(vol=-0x80000000),
    'max-int-reject': dict(vol=0x7FFFFFFF),
}
