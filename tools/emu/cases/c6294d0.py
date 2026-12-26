"""0x6294D0 CScreenInventory::SetUseButtonMode, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6294D0, 373, 'CScreenInventory', 'CScreenInventory::SetUseButtonMode')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
