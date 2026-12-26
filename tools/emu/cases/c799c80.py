"""CVidMode::RenderPointer (exe 0x799C80) - thiscall(), BOOL

The base class version does nothing and returns TRUE.
The object and the arguments are filled with 0xA5, so a store would show.
"""
CASE = {
    'name': 'CVidMode::RenderPointer', 'short': 'CVidMode::RenderPointer',
    'exe': 0x799C80, 'ours': ('map', '?RenderPointer@CVidMode@@UAEHXZ'),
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
