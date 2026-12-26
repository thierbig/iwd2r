"""0x65B580 CScreenSave::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 22
basic blocks of the original.
No set reaches the assertion at 0x65B5FE. No set reaches 0x65B5A7.
"""
import world

CASE = world.case(0x65B580, 275, 'CScreenSave', 'CScreenSave::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
