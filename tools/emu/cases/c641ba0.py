"""0x641BA0 CScreenMap::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 35
basic blocks of the original.
No set reaches the assertions at 0x641BD7, 0x641C49, 0x641CA6, 0x641CD7. No set
reaches 0x641BBE.
"""
import world

CASE = world.case(0x641BA0, 339, 'CScreenMap', 'CScreenMap::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
