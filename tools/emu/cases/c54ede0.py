"""0x54EDE0 CTimerWorld::AdvanceCurrentTime, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x54EDE0, 182, 'CTimerWorld', 'CTimerWorld::AdvanceCurrentTime', clean=True)

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
