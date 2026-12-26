"""0x61E080 CUIControlButtonCharGenHairSkinColor::CUIControlButtonCharGenHairSkinColor, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 17
basic blocks of the original.
No set reaches the assertion at 0x61E120. No set reaches 0x61E10F, 0x61E198.
"""
import world

CASE = world.case(0x61E080, 303, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::CUIControlButtonCharGenHairSkinColor')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
