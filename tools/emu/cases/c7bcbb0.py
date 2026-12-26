"""CVidMode::DrawEllipseHOctant3d (0x7BCBB0): one GL point per list byte
inside the clip rectangle (NULL: all), stepping x every step, y on a set list byte; returns y.

Kept difference: ours adds 0.5 to each coordinate, the exe SUB_PIXEL_SHIFT
(0.2f at 0x848398); the source says why (at 0.2 the arc vanishes between
pixels).  The case plants 0.5 in the exe's cell, so the whole stream compares
and the shift value is the only thing it does not show.  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::DrawEllipseHOctant3d',
    'short': 'CVidMode::DrawEllipseHOctant3d',
    'exe': 0x7BCBB0,
    'ours': ('map', '?DrawEllipseHOctant3d@CVidMode@@QAEHHHHHHPAEPBVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {**gf.gl_extra(*gf.OCTANT_GL), **gf.PTINRECT},
    'returns': 'u32',
}

LIST = (0, 1, 0, 0, 2, 255, 0, 1, 1, 0)


def _arc(n, a4, a5, clip, color=0x0040C080, engine=True):
    return {'xy': (100, 200), 'n': n, 'dir': (a4, a5), 'clip': clip,
            'color': color, 'engine': engine}


SETS = {
    'noclip': _arc(10, 1, 1, None),
    'noclip_back': _arc(10, -1, -1, None, color=0xFF0000FF),
    'inside': _arc(10, -1, 1, (0, 0, 800, 600)),
    'partial': _arc(10, 1, -1, (102, 190, 107, 204)),
    'edges': _arc(10, 1, 1, (100, 200, 103, 203)),      # right/bottom excluded
    'outside': _arc(10, 1, 1, (0, 0, 50, 50)),
    'empty': _arc(0, 1, 1, (0, 0, 800, 600)),
    'empty_noclip': _arc(0, 1, 1, None),
    'noengine': _arc(3, 1, 1, None, engine=False),
}


def build(side, inp, pe, addrs, ctx):
    clip = inp['clip']
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', 0x10,
               [('x', inp['xy'][0], 'val'), ('y', inp['xy'][1], 'val'),
                ('nArcLength', inp['n'], 'val'),
                ('a4', inp['dir'][0], 'val'), ('a5', inp['dir'][1], 'val'),
                ('pPixelList', bytes(LIST), 'ref'),
                ('rClip', gf.dw(*clip), 'ref') if clip else ('rClip', 0, 'val'),
                ('rgbColor', inp['color'], 'val')])
    r.chitin(inp['engine'])
    r.octant_world()
    return r.m
