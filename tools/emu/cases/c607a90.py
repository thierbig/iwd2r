"""0x607A90 CScreenCreateChar::EnableMainPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 25 of the 27
basic blocks of the original.
No set reaches the assertion at 0x607AA8.
"""
import world

CASE = world.case(0x607A90, 276, 'CScreenCreateChar', 'CScreenCreateChar::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
