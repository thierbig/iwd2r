"""CVidMode::RenderFan(const VERTEX_DESC*, INT) -- exe 0x7BD740, static.

FillRect3d with glBegin(GL_TRIANGLE_FAN) and nVertices vertices; the count is
signed (jle 0x7BD7D2), so zero and negative counts draw an empty primitive.
"""
import struct

from vid3d_fixture import GL_DRAW, Fixture, draw_case, vertices

CASE = draw_case(0x7BD740, 'CVidMode::RenderFan', '?RenderFan@CVidMode@@SAXPBUVERTEX_DESC@@H@Z')

FAN = [(i * 11.3, 40 - i * 7.7, i / 9, i / 7, 1 - i / 8, i / 6) for i in range(8)]
SETS = {
    'none': {'n': 0},
    'negative': {'n': -1},
    'one': {'n': 1},
    'three': {'n': 3},
    'eight': {'n': 8},
    'no_engine': {'n': 3, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    return Fixture(side, pe, addrs, GL_DRAW, 'cdecl',
                   args=[('pVertices', vertices(FAN), 'ref'), ('nVertices', struct.pack('<i', inp['n']), 'val')],
                   engine=inp.get('engine', True)).m
