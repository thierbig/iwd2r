"""0x5588A0 CWorldMap::~CWorldMap

Nothing but a jump to CWorldMap::ClearData 0x5588B0 (its own case covers what
that frees); no member is touched afterwards on either side.
"""
CASE = {
    'name': 'CWorldMap::~CWorldMap',
    'short': 'CWorldMap::~CWorldMap',
    'exe': 0x5588A0,
    'ours': ('map', '??1CWorldMap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'clear_orig': 0x5588B0,
        'clear_ours': ('map', '?ClearData@CWorldMap@@QAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, stub
    m, _ = make(CASE, side, pe, addrs, ctx)
    stub(m, 'CWorldMap::ClearData', addrs['clear_' + side], 'thiscall', 0)
    return m


SETS = {
    'once': {},
}
