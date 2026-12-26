"""0x5D40B0 CScreenChapter::UpdateMainPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 18
basic blocks of the original.
No set reaches the assertions at 0x5D40EA, 0x5D414A.
"""
import world

CASE = world.case(0x5D40B0, 209, 'CScreenChapter', 'CScreenChapter::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_pMainPanel': 0}},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
