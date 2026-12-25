"""CVidMode::RenderQuad(const VERTEX_DESC*, INT) -- exe 0x7BD880, static.

RenderFan with glBegin(GL_QUADS), after the assertion nVertices == 4 (line
0x59E = 1438).  The run ends at the assertion on both sides; its arguments are
the compiler's and are not compared.
"""
import struct

from vid3d_fixture import GL_DRAW, Fixture, draw_case, vertices

NAMES = GL_DRAW + ('UtilAssert',)
CASE = draw_case(0x7BD880, 'CVidMode::RenderQuad', '?RenderQuad@CVidMode@@SAXPBUVERTEX_DESC@@H@Z', names=NAMES)

QUAD = [(i * 101.3, 40 - i * 7.7, i / 9, i / 7, 1 - i / 8, i / 6) for i in range(5)]
SETS = {
    'four': {'n': 4},
    'no_engine': {'n': 4, 'engine': False},
    'three_asserts': {'n': 3},
    'five_asserts': {'n': 5},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, GL_DRAW, 'cdecl',
                args=[('pVertices', vertices(QUAD), 'ref'), ('nVertices', struct.pack('<i', inp['n']), 'val')],
                engine=inp.get('engine', True))
    f.stub('UtilAssert', noreturn=True)
    return f.m
