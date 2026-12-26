"""0x629F20 CScreenInventory::CheckEnableButtons, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 29 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x629F20, 316, 'CScreenInventory', 'CScreenInventory::CheckEnableButtons')

SETS = {
    'draw-0': {'seed': 618},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
