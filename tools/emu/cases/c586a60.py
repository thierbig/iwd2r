"""0x586A60 IcewindCVisualEffect::sub_586A60

`cmp byte [esp+4],1` (0x586A60): exactly 1 stores +0 = 1 and sets flag
0x10000; anything else stores 0 and clears the flag.
"""
import struct

CASE = {
    'name': 'IcewindCVisualEffect::sub_586A60',
    'short': 'IcewindCVisualEffect::sub_586A60',
    'exe': 0x586A60,
    'ours': ('map', '?sub_586A60@IcewindCVisualEffect@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCVisualEffect',
    'this_size': 0xc,
    'members': ('field_0', 'm_dwFlags'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import byte_arg, make
    m, _ = make(CASE, side, pe, addrs, ctx, {'m_dwFlags': struct.pack('<I', inp['flags'])},
                [('a1', byte_arg(inp['on']))])
    return m


SETS = {
    'on':      dict(on=1, flags=0),
    'on-kept': dict(on=1, flags=0x12345678),
    'off':     dict(on=0, flags=0xFFFFFFFF),
    'two':     dict(on=2, flags=0xFFFFFFFF),   # only exactly 1 switches it on
}
