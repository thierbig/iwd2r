"""0x61E1E0 CUIControlButtonCharGenHairSkinColor::~CUIControlButtonCharGenHairSkinColor, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 16
basic blocks of the original.
No set reaches 0x61E230, 0x61E254.
"""
import world

CASE = world.case(0x61E1E0, 237, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::~CUIControlButtonCharGenHairSkinColor')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
