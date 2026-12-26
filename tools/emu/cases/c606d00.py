"""0x606D00 CScreenCreateChar::~CScreenCreateChar, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 44 of the 48
basic blocks of the original.
No set reaches 0x606D48 (CVidFont::~CVidFont), 0x606DA1, 0x606DDB, 0x606E43.
"""
import world

CASE = world.case(0x606D00, 589, 'CScreenCreateChar', 'CScreenCreateChar::~CScreenCreateChar')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
