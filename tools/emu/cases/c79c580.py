"""CVidInf::GetCursorSurfaceSize (exe 0x79C580) - thiscall(CSize&), ret 4, BOOL

With a cursor surface (pSurfaces[4], 0x79C586) the size is 256 x 64 and the
result TRUE; without one FALSE and the size stays as it was.
"""
import struct

CASE = {
    'name': 'CVidInf::GetCursorSurfaceSize', 'short': 'CVidInf::GetCursorSurfaceSize',
    'exe': 0x79C580, 'ours': ('map', '?GetCursorSurfaceSize@CVidInf@@UAEHAAVCSize@@@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xD0, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, size, table = blk_alloc(0xD0), blk_alloc(12), blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD0, [('size', size, 12, 'ref')])
    if side == 'ours':
        import layout
        assert layout.our_offsets(ctx['pdb'], 'CVidMode')['pSurfaces'][0] == 0xA0
    m.uc.mem_write(size, b'\xA5' * 12)
    m.uc.mem_write(this + 0xA0, struct.pack('<I', table))
    m.uc.mem_write(table, struct.pack('<9I', *inp['surfaces']))
    return m


SETS = {'there': dict(surfaces=(0, 0, 0, 0, 9, 0, 0, 0, 0)),
        'only-others': dict(surfaces=(1, 2, 3, 4, 0, 6, 7, 8, 9))}
