"""0x655570 CScreenOptions::QuitGame, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
No set reaches the assertion at 0x655583.
"""
import world

CASE = world.case(0x655570, 158, 'CScreenOptions', 'CScreenOptions::QuitGame')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
