"""0x4E6FF0 CImmunitiesSpellLevel::ClearAll

`rep stos` of ten dwords from +0 (0x4E6FF3); the bytes behind them keep
their fill on both sides.
"""
CASE = {
    'name': 'CImmunitiesSpellLevel::ClearAll',
    'short': 'CImmunitiesSpellLevel::ClearAll',
    'exe': 0x4E6FF0,
    'ours': ('map', '?ClearAll@CImmunitiesSpellLevel@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CImmunitiesSpellLevel',
    'this_size': 0x30,
    'members': ('m_levels',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx)
    return m


SETS = {
    'all': {},
}
