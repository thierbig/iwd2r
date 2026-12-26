"""CVidBitmap::SetRes (exe 0x7B3180) - thiscall(CResBitmap*), ret 4, void

Stores the pointer in pRes (+0xA4); the old resource is neither released nor
looked at.
"""
import struct

CASE = {
    'name': 'CVidBitmap::SetRes', 'short': 'CVidBitmap::SetRes',
    'exe': 0x7B3180, 'ours': ('map', '?SetRes@CVidBitmap@@QAEXPAVCResBitmap@@@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xBA, 'members': (),
    'field_mapped': False, 'returns': 'void', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, arg = blk_alloc(0xBA), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xBA, [('pRes', arg, 4, 'val')])
    if side == 'ours':
        import layout
        assert layout.our_offsets(ctx['pdb'], 'CVidBitmap')['pRes'][0] == 0xA4
    m.uc.mem_write(this, b'\xA5' * 0xBA)
    m.uc.mem_write(arg, struct.pack('<I', inp['res']))
    return m


SETS = {'set': dict(res=0x12345678), 'clear': dict(res=0)}
