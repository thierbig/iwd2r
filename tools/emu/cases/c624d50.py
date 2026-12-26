"""0x624D50 CScreenInventory::~CScreenInventory, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 38 of the 43
basic blocks of the original.
No set reaches 0x624D97, 0x624DB1, 0x624DE6, 0x624E4E, 0x624F30.

Left out: the moment at which the animation is deleted: before the tables in
the original, after them in ours.
"""
import world

CASE = world.case(0x624D50, 533, 'CScreenInventory', 'CScreenInventory::~CScreenInventory', skip=("CGameAnimationType->`vectordeletingdtor'", "CGameAnimationType->`vectordeletingdtor'", 'this+0x10a', 'this+0x10b', 'this+0x10c', 'this+0x10d'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
