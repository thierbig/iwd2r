"""0x4E42A0 CUIControlLabel::~CUIControlLabel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 7
basic blocks of the original.
No set reaches 0x4E42F1 (CVidFont::~CVidFont).
"""
import world

CASE = world.case(0x4E42A0, 132, 'CUIControlLabel', 'CUIControlLabel::~CUIControlLabel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
