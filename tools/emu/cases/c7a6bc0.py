"""0x7A6BC0 CNetwork::AddPlayerToList, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 29
basic blocks of the original.
"""
import world

CASE = world.case(0x7A6BC0, 324, 'CNetwork', 'CNetwork::AddPlayerToList')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
