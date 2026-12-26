"""0x60BA30 CScreenCreateChar::ResetClassPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 21 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x60BA30, 336, 'CScreenCreateChar', 'CScreenCreateChar::ResetClassPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
