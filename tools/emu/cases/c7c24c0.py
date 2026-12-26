"""0x7C24C0 CUnknown2::CUnknown2

Six dwords (+0, +4, +8, +0x28, +0x2C, +0x30) become 0 and the list at +0xC
starts empty with block size 10; returns this.
The exe's CPtrList constructor 0x7FB239 runs for real; the vtable words
compare as "stored here", the rest by value.
"""
CASE = {
    'name': 'CUnknown2::CUnknown2',
    'short': 'CUnknown2::CUnknown2',
    'exe': 0x7C24C0,
    'ours': ('map', '??0CUnknown2@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x38,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx)
    return m


SETS = {
    'new': {},
}
