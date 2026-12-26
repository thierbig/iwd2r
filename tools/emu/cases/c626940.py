"""0x626940 CScreenInventory::FetchGroundPile, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 29
basic blocks of the original.
"""
import world

CASE = world.case(0x626940, 401, 'CScreenInventory', 'CScreenInventory::FetchGroundPile')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 1, 'set': {'GetShare#0.ret': 5, 'chitin.m_pObjectGame.m_characterPortraits[1]': 2}},
    'draw-6': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
