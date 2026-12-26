"""0x78E890 CChitin::GetSoundReverbMix(int, int) -> float.

Exe: fld dword [0x84871c] (0.0f); ret 8.

The object and the arguments are all zero bytes in one set and all 0xFF in the
other, so a body that looked at them would differ; writes, the return value
and the final stack pointer are compared.
"""

CASE = {
    'name': 'CChitin::GetSoundReverbMix',
    'short': 'GetSoundReverbMix',
    'exe': 0x78E890,
    'ours': ('map', '?GetSoundReverbMix@CChitin@@UAEMHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_FPSW, UC_X86_REG_ST0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x400)
    cells = [blk_alloc(4) for _ in range(2)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x400,
                [(f'a{i}', c, 4, 'val') for i, c in enumerate(cells)])
    m.uc.mem_write(this, bytes([inp['fill']]) * 0x400)
    for c in cells:
        m.uc.mem_write(c, bytes([inp['fill']]) * 4)
    # the callee pops its own arguments: compare where the stack ends up
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    # the result is on the x87 stack, not in EAX
    m.at_end.append(lambda: ['st0', m.uc.reg_read(UC_X86_REG_ST0)])
    m.at_end.append(lambda: ['x87 top',
                             (m.uc.reg_read(UC_X86_REG_FPSW) >> 11) & 7])
    return m


SETS = {
    'zeros': {'fill': 0},
    'ones': {'fill': 255},
}
