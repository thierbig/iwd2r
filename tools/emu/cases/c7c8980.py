"""0x7C8980 CChitin::InitVariables3D() -> void.

Exe: zero to [ecx+0x2f0] (m_hOpenGL) and [ecx+0x2f4].

The object starts as 0xEE bytes in one set and zero in the other; the whole
object is compared after the run.
"""

CASE = {
    'name': 'CChitin::InitVariables3D',
    'short': 'InitVariables3D',
    'exe': 0x7C8980,
    'ours': ('map', '?InitVariables3D@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': ('m_hOpenGL', 'field_2F4'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for name in CASE['members']:
        m.set_this(off[name], bytes([inp['fill']]) * 4)
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'dirty': {'fill': 238},
    'clean': {'fill': 0},
}
