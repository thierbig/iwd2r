"""0x5D4C50 CUIControlButtonChapterReplay::~CUIControlButtonChapterReplay, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
No set reaches 0x5D4CA4 (CVidFont::~CVidFont).
"""
import world

CASE = world.case(0x5D4C50, 151, 'CUIControlButtonChapterReplay', 'CUIControlButtonChapterReplay::~CUIControlButtonChapterReplay')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
