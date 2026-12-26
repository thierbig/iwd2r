"""0x60BE30 CScreenCreateChar::ResetAbility, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 42 of the 42
basic blocks of the original.
"""
import world

CASE = world.case(0x60BE30, 612, 'CScreenCreateChar', 'CScreenCreateChar::ResetAbility')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
