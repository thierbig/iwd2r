"""0x4406A0 CCacheStatus::InvalidateScreen

Only m_nScreensDrawn (+4) becomes 0.
"""
CASE = {
    'name': 'CCacheStatus::InvalidateScreen',
    'short': 'CCacheStatus::InvalidateScreen',
    'exe': 0x4406A0,
    'ours': ('map', '?InvalidateScreen@CCacheStatus@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CCacheStatus',
    'this_size': 0x20,
    'members': ('m_nScreensDrawn',),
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
