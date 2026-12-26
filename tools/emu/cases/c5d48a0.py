"""0x5D48A0 CScreenChapter::CancelEngine, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5D48A0, 136, 'CScreenChapter', 'CScreenChapter::CancelEngine')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 2, 'set': {'this.m_pTextList': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pTextList.0x0': 8}},
    'draw-4': {'seed': 0, 'set': {'IsSoundPlaying#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
