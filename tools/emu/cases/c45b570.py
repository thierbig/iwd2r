"""0x45B570 CTimerWorld::IsNight, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x45B570, 35, 'CTimerWorld', 'CTimerWorld::IsNight', ours=('map', '?IsNight@CTimerWorld@@QAEEXZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
