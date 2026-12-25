"""0x78E830 CChitin::GetCloseConfirmationFlags() -> DWORD.

Exe: mov eax,0x24; ret -- MB_YESNO | MB_ICONQUESTION.

The object and the arguments are all zero bytes in one set and all 0xFF in the
other, so a body that looked at them would differ; writes, the return value
and the final stack pointer are compared.
"""

CASE = {
    'name': 'CChitin::GetCloseConfirmationFlags',
    'short': 'GetCloseConfirmationFlags',
    'exe': 0x78E830,
    'ours': ('map', '?GetCloseConfirmationFlags@CChitin@@UAEIXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x400)
    cells = [blk_alloc(4) for _ in range(0)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x400,
                [(f'a{i}', c, 4, 'val') for i, c in enumerate(cells)])
    m.uc.mem_write(this, bytes([inp['fill']]) * 0x400)
    for c in cells:
        m.uc.mem_write(c, bytes([inp['fill']]) * 4)
    # the callee pops its own arguments: compare where the stack ends up
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'zeros': {'fill': 0},
    'ones': {'fill': 255},
}
