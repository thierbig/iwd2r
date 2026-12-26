"""0x673A00 CScreenStore::SwitchMainPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 34
basic blocks of the original.
No set reaches the assertions at 0x673A53, 0x673A8F, 0x673AC5, 0x673AE9.
"""
import world

CASE = world.case(0x673A00, 350, 'CScreenStore', 'CScreenStore::SwitchMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
