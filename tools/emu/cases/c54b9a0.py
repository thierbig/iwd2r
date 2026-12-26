"""0x54B9A0 CStore::Marshal, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 37 of the 59
basic blocks of the original.
"""
import world

CASE = world.case(0x54B9A0, 1043, 'CStore', 'CStore::Marshal', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 4, 'set': {'this.m_nBuyTypes': 3}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
