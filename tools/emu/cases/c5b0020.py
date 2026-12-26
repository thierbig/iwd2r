"""0x5B0020 CInfGame::StepAnimation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 1040 of the 1189
basic blocks of the original.
"""
import world

CASE = world.case(0x5B0020, 27395, 'CInfGame', 'CInfGame::StepAnimation')

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
