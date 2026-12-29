"""0x6470D0 CScreenMovies::~CScreenMovies, in a made-up world (tools/emu/world.py).

3 seeds run with the planted m_pMovies list, so they take the delete arm
at 0x647105 (virtual deleting-dtor through [m_pMovies], then
m_pMovies = NULL at 0x64710c); draw-3 pins m_pMovies == NULL so both
machines skip the delete at the je 0x647103 -> 0x647116. Together they
cover all 7 basic blocks. The member dtors afterwards (~CVidFont on
this+0x2b0 via 0x792d10, ~CUIManager on this+0x30 via 0x4d3ab0, and the
base dtor 0x7b5480) run in every set.
"""
import world

CASE = world.case(0x6470D0, 133, 'CScreenMovies', 'CScreenMovies::~CScreenMovies')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'this.m_pMovies': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
