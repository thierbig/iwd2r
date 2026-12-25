"""CVidMode::DrawLine3d (0x7BC250): clip, colour, blend and texture off,
width 1, two vertices.  The line is drawn from its upper/left end; a
horizontal or vertical line is one pixel longer, a single point is not.
CVidMode::ClipLine (0x795980) runs for real on both sides, so 'outside' is
its FALSE return and the clip sets carry its moved end points.  Fixture:
gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::DrawLine3d',
    'short': 'CVidMode::DrawLine3d',
    'exe': 0x7BC250,
    'ours': ('map', '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': gf.gl_extra(*gf.LINE_GL),
    'returns': 'u32',
}

CLIP = (0, 0, 800, 600)


def _line(x1, y1, x2, y2, clip=CLIP, color=0x0040C080, engine=True):
    return {'line': (x1, y1, x2, y2), 'clip': clip, 'color': color,
            'engine': engine}


SETS = {
    'down_right': _line(10, 20, 300, 170),
    'up_left': _line(300, 170, 10, 20),
    'down_left': _line(300, 20, 10, 170),
    'up_right': _line(10, 170, 300, 20),
    'right': _line(10, 50, 90, 50),
    'left': _line(90, 50, 10, 50),
    'down': _line(33, 5, 33, 105, color=0xFF0000FF),
    'up': _line(33, 105, 33, 5, color=0x0000FF00),
    'point': _line(70, 71, 70, 71, color=0),
    'clipped': _line(-50, -20, 900, 700, clip=(40, 30, 400, 350)),
    'clip_steep': _line(200, -300, 240, 1200, clip=(40, 30, 400, 350)),
    'negative': _line(-30, -40, -5, -9, clip=(-100, -100, 100, 100)),
    'outside': _line(900, 10, 1000, 20),
    'noengine': _line(10, 20, 300, 170, engine=False),
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', 0x10,
               [('n%d' % i, v, 'val') for i, v in enumerate(inp['line'])]
               + [('rSurface', gf.dw(*inp['clip']), 'ref'),
                  ('rgbColor', inp['color'], 'val')])
    r.chitin(inp['engine'])
    r.gl(*gf.LINE_GL)
    return r.m
