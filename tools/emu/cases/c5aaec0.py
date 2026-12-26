"""0x5AAEC0 CInfGame::SaveMultiPlayerPermissions, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 32 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x5AAEC0, 715, 'CInfGame', 'CInfGame::SaveMultiPlayerPermissions')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
