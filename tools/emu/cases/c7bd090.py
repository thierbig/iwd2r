"""CVidMode::OutlinePoly3d (0x7BD090): one DrawLine3d (0x7BC250, its own
case) per edge and the closing one from the last vertex to the first, every
point less ptOffset.  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::OutlinePoly3d',
    'short': 'CVidMode::OutlinePoly3d',
    'exe': 0x7BD090,
    'ours': ('map', '?OutlinePoly3d@CVidMode@@QAEHPBVCPoint@@FABVCRect@@IABV2@@Z'),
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
    'triangle': {'poly': (10, 20, 300, 25, 150, 400), 'n': 3, 'ofs': (7, -9)},
    'five': {'poly': (1, 2, 30, 4, 50, 60, 20, 80, -9, 40), 'n': 5, 'ofs': (100, 200)},
    'segment': {'poly': (10, 20, 300, 25), 'n': 2, 'ofs': (0, 0)},
    'single': {'poly': (10, 20), 'n': 1, 'ofs': (3, 4)},
    # the count is a word: the exe reads it with movsx at 0x7BD093/0x7BD10F
    'word_count': {'poly': (10, 20, 300, 25, 150, 400), 'n': 0x7770003, 'ofs': (1, 1)},
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', 0x10,
               [('pPoly', gf.dw(*inp['poly']), 'ref'),
                ('nVertices', inp['n'], 'val'),
                ('rSurface', gf.dw(0, 1, 800, 600), 'ref'),
                ('rgbColor', 0x0040C080, 'val'),
                ('ptOffset', gf.dw(*inp['ofs']), 'ref')])
    r.line_stub(r.a('line'))
    return r.m
