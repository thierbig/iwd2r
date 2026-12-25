"""CVidInf::FXClear (exe 0x79D030) - static(void* pSurface, INT nSize)

Clears nSize DWORDs (0x79D03A-0x79D03C: rep stosd), not bytes.  The exe pops its
two arguments (ret 8), ours is __cdecl; the arguments are the same.
"""
import struct

import lib_model

CASE = {
    'name': 'CVidInf::FXClear', 'short': 'CVidInf::FXClear',
    'exe': 0x79D030, 'ours': ('map', '?FXClear@CVidInf@@SAXPAXH@Z'),
    'convention': 'cdecl', 'this_class': None, 'this_size': 0x10, 'members': (),
    'field_mapped': False, 'returns': 'void', 'extra': lib_model.extra('mem_ours'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, buf, size = blk_alloc(0x10), blk_alloc(0x40), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 0x10, [('surface', buf, 0x40, 'ref'), ('size', size, 4, 'val')])
    lib_model.Lib(m, side, addrs)
    m.uc.mem_write(buf, b'\xA5' * 0x40)
    m.uc.mem_write(size, struct.pack('<I', inp['size']))
    return m


SETS = {'none': dict(size=0), 'one': dict(size=1), 'some': dict(size=9), 'all': dict(size=16)}
