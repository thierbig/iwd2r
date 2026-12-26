"""0x54EEA0 CTimerWorld::AddCurrentTime, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x54EEA0, 143, 'CTimerWorld', 'CTimerWorld::AddCurrentTime', clean=True)

SETS = {
    'draw-0': {'seed': 22},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
