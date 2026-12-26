"""0x629660 CScreenInventory::SetAbilitiesButtonMode, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x629660, 211, 'CScreenInventory', 'CScreenInventory::SetAbilitiesButtonMode')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
