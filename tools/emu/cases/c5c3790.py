"""0x5C3790 CInfGame::ChangeBiography, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 46 of the 54
basic blocks of the original.
"""
import world

CASE = world.case(0x5C3790, 902, 'CInfGame', 'CInfGame::ChangeBiography')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 25},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
