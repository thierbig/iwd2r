"""0x630810 CScreenInventory::FindFreePersonalSlot, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
No set reaches the assertion at 0x63085B.
"""
import world

CASE = world.case(0x630810, 284, 'CScreenInventory', 'CScreenInventory::FindFreePersonalSlot')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 27},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
