"""CVidMode::GetType (exe 0x799B30) - thiscall(), int

The base class version does nothing and returns 0xFF.
The object and the arguments are filled with 0xA5, so a store would show.
"""
CASE = {
    'name': 'CVidMode::GetType', 'short': 'CVidMode::GetType',
    'exe': 0x799B30, 'ours': ('map', '?GetType@CVidMode@@UAEHXZ'),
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
