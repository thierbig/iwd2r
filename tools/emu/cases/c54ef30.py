"""0x54EF30 CTimerWorld::UpdateTime, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x54EF30, 44, 'CTimerWorld', 'CTimerWorld::UpdateTime', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
