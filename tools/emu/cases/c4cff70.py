"""0x4CFF70 CGameTrigger::Marshal, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 29
basic blocks of the original.
"""
import world

CASE = world.case(0x4CFF70, 700, 'CGameTrigger', 'CGameTrigger::Marshal')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
