"""CVidInf::GetNumVRamSurfaces (exe 0x79AFE0) - thiscall(), int

Returns m_nVRamSurfaces, the DWORD at +0x67c.  The bytes around it differ, so a
neighbour or a narrower read would show.
"""
import struct

CASE = {
    'name': 'CVidInf::GetNumVRamSurfaces', 'short': 'CVidInf::GetNumVRamSurfaces',
    'exe': 0x79AFE0, 'ours': ('map', '?GetNumVRamSurfaces@CVidInf@@UAEHXZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x700, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x700)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x700, [])
    off = 0x67c
    if side == 'ours':
        import layout
        off = layout.our_offsets(ctx['pdb'], 'CVidInf')['m_nVRamSurfaces'][0]
    m.uc.mem_write(this, bytes(i * 7 + 3 & 0xFF for i in range(0x700)))
    m.uc.mem_write(this + off, struct.pack('<I', inp['value']))
    return m


SETS = {'zero': dict(value=0), 'small': dict(value=0x12345678), 'ones': dict(value=0xFFFFFFFF)}
