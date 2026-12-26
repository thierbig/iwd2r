"""0x655610 CScreenOptions::SaveGraphicModeOptions, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x655610, 174, 'CScreenOptions', 'CScreenOptions::SaveGraphicModeOptions')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
