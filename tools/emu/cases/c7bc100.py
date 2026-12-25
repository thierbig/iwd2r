"""CVidMode::ActivateVideoMode (exe 0x7BC100) - thiscall(CVidMode*, HWND, BOOLEAN), ret 0xC, BOOL

The base class version does nothing and returns TRUE.
The object and the arguments are filled with 0xA5, so a store would show and so
would a wrong number of popped arguments (the callee cleans the stack).
"""
CASE = {
    'name': 'CVidMode::ActivateVideoMode', 'short': 'CVidMode::ActivateVideoMode',
    'exe': 0x7BC100, 'ours': ('map', '?ActivateVideoMode@CVidMode@@UAEHPAV1@PAUHWND__@@E@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 256, 'members': (),
    'field_mapped': False, 'returns': 'u32', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(256)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [(f'a{i}', this + 0xE0 + 4 * i, 4, 'val') for i in range(3)])
    m.uc.mem_write(this, b'\xA5' * 0x100)
    m.at_end.append(lambda: ['popped', [m.uc.reg_read(UC_X86_REG_ESP) - m.entry_esp]])
    return m


SETS = {'dirty': dict()}
