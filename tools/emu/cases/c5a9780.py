"""0x5A9780 CInfGame::sub_5A9780, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9780, 73, 'CInfGame', 'CInfGame::sub_5A9780')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'arg0': 49}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
