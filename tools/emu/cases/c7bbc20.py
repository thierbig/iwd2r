"""CVideo::InitializeRenderEnv (0x7BBC20): the start state of a new GL
context, 16 commands each followed by the result check, then field_136 =
GL_RGBA.  SCREENWIDTH/SCREENHEIGHT are unsigned words, and glOrtho takes them
as doubles with the height at the bottom.  Fixture: gl_fixture.
"""
import gl_fixture as gf

NAMES = ('glClearColor', 'glClearDepth', 'glPixelStorei', 'glEnable',
         'glDisable', 'glFrontFace', 'glCullFace', 'glBlendFunc',
         'glShadeModel', 'glViewport', 'glMatrixMode', 'glPushMatrix',
         'glLoadIdentity', 'glOrtho', 'glClear')

CASE = {
    'name': 'CVideo::InitializeRenderEnv',
    'short': 'CVideo::InitializeRenderEnv',
    'exe': 0x7BBC20,
    'ours': ('map', '?InitializeRenderEnv@CVideo@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x168,
    'members': (),
    'field_mapped': False,
    'extra': {**gf.gl_extra(*NAMES), **gf.SCREEN},
    'returns': 'void',
}

SETS = {
    '800x600': {'size': (800, 600), 'engine': True},
    '1024x768': {'size': (1024, 768), 'engine': True},
    'unsigned': {'size': (0xFFFF, 0x8001), 'engine': True},
    'noengine': {'size': (800, 600), 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', CASE['this_size'], [])
    r.chitin(inp['engine'])
    r.screen(*inp['size'])
    r.gl(*NAMES)
    return r.m
