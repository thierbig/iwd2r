"""0x5A9830 CInfGame::sub_5A9830, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 16 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9830, 182, 'CInfGame', 'CInfGame::sub_5A9830')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 19},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
