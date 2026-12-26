"""0x61E430 CUIControlButtonCharGenHairSkinColor::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 34 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x61E430, 730, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::Render')

SETS = {
    'draw-0': {'seed': 23},
    'draw-1': {'seed': 1, 'set': {'this.m_pPalette': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 16},
    'draw-6': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
