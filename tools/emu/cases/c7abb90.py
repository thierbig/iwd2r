"""CVidMode::GetPalette (exe 0x7ABB90) - thiscall(), RGBQUAD*

The base class version does nothing and returns NULL.
The object and the arguments are filled with 0xA5, so a store would show.
"""
CASE = {
    'name': 'CVidMode::GetPalette', 'short': 'CVidMode::GetPalette',
    'exe': 0x7ABB90, 'ours': ('map', '?GetPalette@CVidMode@@UAEPAURGBQUAD@@XZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 256, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(256)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 256, [])
    m.uc.mem_write(this, b'\xA5' * 0x100)
    return m


SETS = {'dirty': dict()}
