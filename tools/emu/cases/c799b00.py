"""CVidMode::GetCursorSurfaceSize (exe 0x799B00) - thiscall(CSize&), ret 4, BOOL

The base class has no cursor surface: clears the size, returns FALSE.  (The exe
folds GetFXSize into the same body.)
"""
CASE = {
    'name': 'CVidMode::GetCursorSurfaceSize', 'short': 'CVidMode::GetCursorSurfaceSize',
    'exe': 0x799B00, 'ours': ('map', '?GetCursorSurfaceSize@CVidMode@@UAEHAAVCSize@@@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xD0, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, size = blk_alloc(0xD0), blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD0, [('size', size, 12, 'ref')])
    m.uc.mem_write(size, b'\xA5' * 12)
    return m


SETS = {'dirty': dict()}
