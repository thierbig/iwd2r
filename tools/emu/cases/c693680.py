"""0x693680 CScreenWorld::CheckEndOfHardPause, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x693680, 141, 'CScreenWorld', 'CScreenWorld::CheckEndOfHardPause')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
