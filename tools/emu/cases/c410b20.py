"""0x410B20 CAICondition::CAICondition

An empty trigger list with block size 10; returns this.
The exe's CPtrList constructor 0x7FB239 runs for real; the vtable words
compare as "stored here", the rest by value.
"""
CASE = {
    'name': 'CAICondition::CAICondition',
    'short': 'CAICondition::CAICondition',
    'exe': 0x410B20,
    'ours': ('map', '??0CAICondition@@QAE@XZ'),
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
    m, _ = make(CASE, side, pe, addrs, ctx)
    return m


SETS = {
    'new': {},
}
