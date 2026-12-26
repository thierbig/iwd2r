"""0x54F1D0 CTimerWorld::GetCurrentTimeString, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 92 of the 99
basic blocks of the original.
"""
import world

CASE = world.case(0x54F1D0, 1944, None, 'CTimerWorld::GetCurrentTimeString')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 421},
    'draw-6': {'seed': 30},
    'draw-7': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
