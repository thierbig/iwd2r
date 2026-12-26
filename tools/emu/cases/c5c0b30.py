"""0x5C0B30 CInfGame::sub_5C0B30, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x5C0B30, 123, 'CInfGame', 'CInfGame::sub_5C0B30')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
