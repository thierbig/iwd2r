"""0x629B90 CScreenInventory::OnUseButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 39
basic blocks of the original.
"""
import world

CASE = world.case(0x629B90, 519, 'CScreenInventory', 'CScreenInventory::OnUseButtonClick')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 131},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
