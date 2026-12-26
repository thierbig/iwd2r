"""0x448430 CColorRanges::CColorRanges

An empty list.  The exe takes the block size as an argument; its one caller
(0x443E9C/0x443EB8) passes 10, which is what
ours always uses (the extra stack word is ignored there).
The exe's CPtrList constructor 0x7FB239 runs for real; the vtable words
compare as "stored here", the rest by value.
"""
CASE = {
    'name': 'CColorRanges::CColorRanges',
    'short': 'CColorRanges::CColorRanges',
    'exe': 0x448430,
    'ours': ('map', '??0CColorRanges@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx,
                args=[('nBlockSize', 10)])
    return m


SETS = {
    'new': {},
}
