"""0x5B75C0 CInfGame::GetGroundPile, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x5B75C0, 353, 'CInfGame', 'CInfGame::GetGroundPile')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
