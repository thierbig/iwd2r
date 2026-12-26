"""0x5B7730 CInfGame::CanTakeContainerItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x5B7730, 282, 'CInfGame', 'CInfGame::CanTakeContainerItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
