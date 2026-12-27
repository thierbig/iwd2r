"""0x624D50 CScreenInventory::~CScreenInventory, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 41 of the 43
basic blocks of the original.
draw-3 walks the both-anims-NULL arms 0x624D97/0x624DB1, draw-4 the
empty-buffer arm 0x624E4E.  No set reaches 0x624DE6 (its pin on
this+0x1486 does not bind; the twin arm 0x624E4E covers the same shape)
or 0x624F30: the latter needs this+0x10a non-NULL again at the tail
after the early delete zeroed it, and no callee in the stubbed world
writes the cell.

Left out: the moment at which the animation is deleted: before the tables in
the original, after them in ours.
"""
import world

CASE = world.case(0x624D50, 533, 'CScreenInventory', 'CScreenInventory::~CScreenInventory', skip=("CGameAnimationType->`vectordeletingdtor'", "CGameAnimationType->`vectordeletingdtor'", 'this+0x10a', 'this+0x10b', 'this+0x10c', 'this+0x10d'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'this+0x110': 0, 'this+0x10a': 0}},
    'draw-4': {'seed': 4, 'set': {'this+0x1486': 0, 'this+0x1462': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
