"""0x442B90 CChatBuffer::CChatBuffer

An empty message list with block size 10, message count (+0x1C) 0; returns this.
The exe's CPtrList constructor 0x7FB239 runs for real; the vtable words
compare as "stored here", the rest by value.
"""
CASE = {
    'name': 'CChatBuffer::CChatBuffer',
    'short': 'CChatBuffer::CChatBuffer',
    'exe': 0x442B90,
    'ours': ('map', '??0CChatBuffer@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x24,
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
