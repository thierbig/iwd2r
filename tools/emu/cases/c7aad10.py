"""Case 0x7AAD10 -- CSoundChannel::SetType(int nNewChannelType).

Exe disasm 0x7AAD10: if arg in {0,1,2,3} store m_nType [+4] = arg;
otherwise no store; ret 4. Ours src/CSoundChannel.cpp:26 matches. This
is 0x5A-poisoned with m_nType preset 0x55 so rejected values prove no
store; returns void.
"""
import struct

CASE = {
    'name': 'CSoundChannel::SetType',
    'short': 'CSoundChannel::SetType',
    'exe': 0x7AAD10,
    'ours': '?SetType@CSoundChannel@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CSoundChannel',
    'this_size': 0x2C,
    'members': ('m_nType',),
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
                [('nNewChannelType', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nType'], struct.pack('<I', 0x55))
    m.set_arg('nNewChannelType', 0,
              struct.pack('<I', inp['type'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'type0': dict(type=0),
    'type1': dict(type=1),
    'type2': dict(type=2),
    'type3': dict(type=3),
    'type4-reject': dict(type=4),
    'minus-one-reject': dict(type=-1),
    'high-bit-reject': dict(type=0x80000000),
    'byte-mask-reject': dict(type=0x100),
}
