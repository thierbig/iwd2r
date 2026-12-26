"""0x47B140 CGameAreaNotes::sub_47B140

Returns the byte at +0x8D.
"""
CASE = {
    'name': 'CGameAreaNotes::sub_47B140',
    'short': 'CGameAreaNotes::sub_47B140',
    'exe': 0x47B140,
    'ours': ('map', '?sub_47B140@CGameAreaNotes@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAreaNotes',
    'this_size': 0x90,
    'members': ('field_8D',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, {'field_8D': bytes([inp['value']])})
    return m


SETS = {
    'zero': dict(value=0),
    'one':  dict(value=1),
    'raw':  dict(value=0x80),
}
