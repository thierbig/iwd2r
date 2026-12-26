"""0x691090 CScreenWorld::CancelPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
No set reaches 0x6910BF (CScreenWorld::StopCommand), 0x6910C6.
"""
import world

CASE = world.case(0x691090, 115, 'CScreenWorld', 'CScreenWorld::CancelPopup')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 21},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15, 'set': {'StopContainer#0.ret': 3}},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
