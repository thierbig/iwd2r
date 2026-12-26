"""CVidMode::DrawRect3d (0x7BC500): the four sides through DrawLine3d
(0x7BC250, its own case), clockwise from the top left.  All four coordinates
differ, so a swapped argument shows.  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::DrawRect3d',
    'short': 'CVidMode::DrawRect3d',
    'exe': 0x7BC500,
    'ours': ('map', '?DrawRect3d@CVidMode@@QAEHABVCRect@@0I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'line_orig': 0x7BC250,
        'line_ours': ('map', '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'box': {'r': (10, 20, 300, 170), 'clip': (0, 1, 800, 600), 'color': 0x0040C080},
    'inverted': {'r': (300, 170, -10, -20), 'clip': (5, 6, 7, 8), 'color': 0xFF123456},
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', 0x10,
               [('r', gf.dw(*inp['r']), 'ref'),
                ('rClip', gf.dw(*inp['clip']), 'ref'),
                ('rgbColor', inp['color'], 'val')])
    r.line_stub(r.a('line'))
    return r.m
