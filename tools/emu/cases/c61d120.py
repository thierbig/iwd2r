"""0x61D120 CUIControlButtonCharGenAppearancePortrait::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 41
basic blocks of the original.
No set reaches 0x61D3A3 (CVidBitmap::~CVidBitmap).
"""
import world

CASE = world.case(0x61D120, 691, 'CUIControlButtonCharGenAppearancePortrait', 'CUIControlButtonCharGenAppearancePortrait::Render')

SETS = {
    'draw-0': {'seed': 5, 'set': {'GetResObject#0.ret': 0}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 513},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
