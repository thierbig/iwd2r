"""0x5AA350 CInfGame::SaveOptions, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 119 of the 119
basic blocks of the original.
"""
import world

CASE = world.case(0x5AA350, 2257, 'CInfGame', 'CInfGame::SaveOptions')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
