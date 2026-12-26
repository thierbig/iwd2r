"""0x5D30C0 CScreenChapter::~CScreenChapter, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5D30C0, 191, 'CScreenChapter', 'CScreenChapter::~CScreenChapter')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0, 'set': {'this.m_pTextList': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
