"""CVidMode::GetPointer (exe 0x799F90) - thiscall(), CVidCell*

Returns m_pPointerVidCell, the DWORD at +0x8a.  The bytes around it differ, so a
neighbour or a narrower read would show.
"""
import struct

CASE = {
    'name': 'CVidMode::GetPointer', 'short': 'CVidMode::GetPointer',
    'exe': 0x799F90, 'ours': ('map', '?GetPointer@CVidMode@@UAEPAVCVidCell@@XZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xd0, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xd0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xd0, [])
    off = 0x8a
    if side == 'ours':
        import layout
        off = layout.our_offsets(ctx['pdb'], 'CVidMode')['m_pPointerVidCell'][0]
    m.uc.mem_write(this, bytes(i * 7 + 3 & 0xFF for i in range(0xd0)))
    m.uc.mem_write(this + off, struct.pack('<I', inp['value']))
    return m


SETS = {'zero': dict(value=0), 'small': dict(value=0x12345678), 'ones': dict(value=0xFFFFFFFF)}
