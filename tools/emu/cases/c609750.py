"""0x609750 CScreenCreateChar::ResetCustomSoundsPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 18 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x609750, 419, 'CScreenCreateChar', 'CScreenCreateChar::ResetCustomSoundsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
