"""0x60E080 CScreenCreateChar::UpdateCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 35 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x60E080, 581, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
