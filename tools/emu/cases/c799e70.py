"""CVidMode::PrintScreen (exe 0x799E70) - thiscall(), void

Asks for a screen shot: stores the byte 1 in m_bPrintScreen (+0x8F).
"""
CASE = {
    'name': 'CVidMode::PrintScreen', 'short': 'CVidMode::PrintScreen',
    'exe': 0x799E70, 'ours': ('map', '?PrintScreen@CVidMode@@UAEXXZ'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xD0, 'members': (),
    'field_mapped': False, 'returns': 'void', 'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD0, [])
    if side == 'ours':
        import layout
        assert layout.our_offsets(ctx['pdb'], 'CVidMode')['m_bPrintScreen'][0] == 0x8F
    m.uc.mem_write(this, bytes([inp['fill']]) * 0xD0)
    return m


SETS = {'dirty': dict(fill=0xA5), 'zero': dict(fill=0)}
