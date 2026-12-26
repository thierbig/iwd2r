"""0x61C650 CUIControlButtonCharGenPortrait::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 37 of the 41
basic blocks of the original.
No set reaches 0x61C792, 0x61C7B2, 0x61C8BF (CVidBitmap::~CVidBitmap).
"""
import world

CASE = world.case(0x61C650, 671, 'CUIControlButtonCharGenPortrait', 'CUIControlButtonCharGenPortrait::Render')

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 8},
    'draw-6': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
