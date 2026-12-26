"""0x609170 CScreenCreateChar::ResetBiographyPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x609170, 374, 'CScreenCreateChar', 'CScreenCreateChar::ResetBiographyPanel')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
