"""CVidMode::FillRect3d(const VERTEX_DESC*) -- exe 0x7BD140, static.

Alpha-blended quad.  The compared stream is glDisable(TEXTURE_2D),
glEnable(BLEND), glBlendFunc(SRC_ALPHA, ONE_MINUS_SRC_ALPHA), glBegin(QUADS),
four colour/vertex pairs (each coordinate plus SUB_PIXEL_SHIFT), glEnd,
glDisable(BLEND), with CheckResults3d(0) on the active video mode after each
state change.  Without an active engine the mode is NULL on both sides.
"""
from vid3d_fixture import GL_DRAW, Fixture, draw_case, vertices

CASE = draw_case(0x7BD140, 'CVidMode::FillRect3d', '?FillRect3d@CVidMode@@SAXPBUVERTEX_DESC@@@Z')

QUAD = [(0, 0, .1, .2, .3, .4), (0, 600, .5, .6, .7, .8), (800, 600, 1, 0, 1, 0), (800, 0, .9, .8, .7, 1)]
SETS = {
    'quad': {'v': QUAD},
    'fraction': {'v': [(x + .37, y - 1234.56, r, g, b, a) for x, y, r, g, b, a in QUAD]},
    'large': {'v': [(x * 1e6 + 3, -y * 1e7, r, g, b, a) for x, y, r, g, b, a in QUAD]},
    'no_engine': {'v': QUAD, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    return Fixture(side, pe, addrs, GL_DRAW, 'cdecl', args=[('pVertices', vertices(inp['v']), 'ref')],
                   engine=inp.get('engine', True)).m
