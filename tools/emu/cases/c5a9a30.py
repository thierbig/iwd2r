"""0x5A9A30 CInfGame::LoadKey, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9A30, 200, 'CInfGame', 'CInfGame::LoadKey')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
