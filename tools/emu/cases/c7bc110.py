"""CVidMode::Set3dClipRect (0x7BC110), static: glScissor(left,
SCREENHEIGHT - bottom, width, height) and the result check, only with a
3D-accelerated video.  SCREENHEIGHT is an unsigned word (set 'tall').
Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVidMode::Set3dClipRect',
    'short': 'CVidMode::Set3dClipRect',
    'exe': 0x7BC110,
    'ours': ('map', '?Set3dClipRect@CVidMode@@SAXABVCRect@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {**gf.gl_extra('glScissor'), **gf.SCREEN},
    'returns': 'void',
}

SETS = {
    'inner': {'clip': (10, 20, 330, 260), 'h': 600, 'is3d': 1, 'engine': True},
    'full': {'clip': (0, 0, 1024, 768), 'h': 768, 'is3d': 1, 'engine': True},
    'offscreen': {'clip': (-40, -7, 5, 700), 'h': 600, 'is3d': 1, 'engine': True},
    'inverted': {'clip': (90, 80, 30, 20), 'h': 600, 'is3d': 1, 'engine': True},
    'tall': {'clip': (1, 2, 3, 4), 'h': 0x9000, 'is3d': 1, 'engine': True},
    'software': {'clip': (10, 20, 330, 260), 'h': 600, 'is3d': 0, 'engine': True},
    'noengine': {'clip': (10, 20, 330, 260), 'h': 600, 'is3d': 1, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'cdecl', 0,
               [('rClip', gf.dw(*inp['clip']), 'ref')])
    r.chitin(inp['engine'], inp['is3d'])
    r.screen(800, inp['h'])
    r.gl('glScissor')
    return r.m
