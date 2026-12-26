"""0x6290C0 CScreenInventory::UpdateErrorPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
No set reaches the assertion at 0x6290E4.
"""
import world

CASE = world.case(0x6290C0, 94, 'CScreenInventory', 'CScreenInventory::UpdateErrorPanel')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
