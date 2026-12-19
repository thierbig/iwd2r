"""Case 0x7AB310 -- CSoundMixer::GetListenPosition(CPoint& pos, LONG& posZ).

Exe disasm 0x7AB310:
  *param1 = *(int*)(this+0xE4)      ; pos.x = m_nXCoordinate
  param1[1] = *(int*)(this+0xE8)    ; pos.y = m_nYCoordinate
  *param2 = *(int*)(this+0xEC)      ; posZ  = m_nZCoordinate
Ours src/CSoundMixer.cpp:197 writes pos.x/pos.y/posZ from the three
members (offsets resolved live from the build PDB). Out-param blocks are
0x5A-poisoned and snapshotted so all 12 written bytes are compared by
state; returns void.
"""
import struct

CASE = {
    'name': 'CSoundMixer::GetListenPosition',
    'short': 'CSoundMixer::GetListenPosition',
    'exe': 0x7AB310,
    'ours': '?GetListenPosition@CSoundMixer@@QAEXAAVCPoint@@AAH@Z',
    'convention': 'thiscall',
    'this_class': 'CSoundMixer',
    'this_size': 0x17A,
    'members': ('m_nXCoordinate', 'm_nYCoordinate', 'm_nZCoordinate'),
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
    pos = blk_alloc(8)
    posz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pos', pos, 8, 'ref'),
                 ('posZ', posz, 4, 'ref')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nXCoordinate'],
               struct.pack('<I', inp['x'] & 0xFFFFFFFF))
    m.set_this(off['m_nYCoordinate'],
               struct.pack('<I', inp['y'] & 0xFFFFFFFF))
    m.set_this(off['m_nZCoordinate'],
               struct.pack('<I', inp['z'] & 0xFFFFFFFF))
    m.uc.mem_write(pos, b'\x5A' * 8)
    m.uc.mem_write(posz, b'\x5A' * 4)
    m.this_init = bytes(m.uc.mem_read(this, size))
    m.block_init['pos'] = bytes(m.uc.mem_read(pos, 8))
    m.block_init['posZ'] = bytes(m.uc.mem_read(posz, 4))
    return m


SETS = {
    'positive': dict(x=100, y=200, z=300),
    'zeros': dict(x=0, y=0, z=0),
    'negatives': dict(x=-1, y=-2, z=-3),
    'extremes': dict(x=-0x80000000, y=0x7FFFFFFF, z=-0x80000000),
    'pattern': dict(x=0x12345678, y=0x9ABCDEF0, z=0x0FEDCBA9),
}
