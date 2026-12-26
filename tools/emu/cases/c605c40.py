"""0x605C40 CScreenCreateChar::CScreenCreateChar, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 108 of the 108
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x605C40, 4119, 'CScreenCreateChar', 'CScreenCreateChar::CScreenCreateChar')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
