"""0x586AC0 IcewindCVisualEffect::sub_586AC0

The switch is `cmp dl,1` on the BYTE argument (0x586AC6): exactly 1 stores
+3 = 1, the translucency +4 and flag 0x2; anything else clears all three.
"""
import struct

CASE = {
    'name': 'IcewindCVisualEffect::sub_586AC0',
    'short': 'IcewindCVisualEffect::sub_586AC0',
    'exe': 0x586AC0,
    'ours': ('map', '?sub_586AC0@IcewindCVisualEffect@@QAEXEH@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCVisualEffect',
    'this_size': 0xc,
    'members': ('field_3', 'm_nTransValue', 'm_dwFlags'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import byte_arg, make
    m, _ = make(CASE, side, pe, addrs, ctx, {'m_dwFlags': struct.pack('<I', inp['flags'])},
                [('a1', byte_arg(inp['on'])), ('nTransValue', inp['trans'])])
    return m


SETS = {
    'on':      dict(on=1, trans=0x80, flags=0),
    'on-kept': dict(on=1, trans=-1, flags=0xFFFFFFFF),
    'off':     dict(on=0, trans=0x80, flags=0xFFFFFFFF),
    'two':     dict(on=2, trans=0x80, flags=0xFFFFFFFF),   # only exactly 1 switches it on
}
