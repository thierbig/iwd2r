"""0x7792D0 CUIControlButtonCharGenAppearancePortrait::CUIControlButtonCharGenAppearancePortrait, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x7792D0, 95, 'CUIControlButtonCharGenAppearancePortrait', 'CUIControlButtonCharGenAppearancePortrait::CUIControlButtonCharGenAppearancePortrait')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
