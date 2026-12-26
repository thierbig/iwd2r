"""0x54C020 CStore::GetNumItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x54C020, 39, 'CStore', 'CStore::GetNumItems')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
