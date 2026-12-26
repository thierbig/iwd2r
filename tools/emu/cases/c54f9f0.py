"""0x54F9F0 CTimerWorld::StopTime, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x54F9F0, 72, 'CTimerWorld', 'CTimerWorld::StopTime', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
