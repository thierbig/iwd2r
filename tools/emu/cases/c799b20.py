"""CVidMode::GetFXSurface (exe 0x799B20) - thiscall(INT&, DWORD), ret 8, BOOL

The base class has no effect surface: sets the number to 0, returns FALSE.
"""
CASE = {
    'name': 'CVidMode::GetFXSurface', 'short': 'CVidMode::GetFXSurface',
    'exe': 0x799B20, 'ours': ('map', '?GetFXSurface@CVidMode@@UAEHAAHI@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xD0, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, out = blk_alloc(0xD0), blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD0, [('nSurface', out, 8, 'ref'), ('flags', out + 8, 4, 'val')])
    m.uc.mem_write(out, b'\xA5' * 12)
    return m


SETS = {'dirty': dict()}
