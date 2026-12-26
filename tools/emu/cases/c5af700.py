"""0x5AF700 CInfGame::RemoveFamiliarResRef, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x5AF700, 110, 'CInfGame', 'CInfGame::RemoveFamiliarResRef')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
