"""0x778C50 CUIControlButtonCharacterAppearanceRight::~CUIControlButtonCharacterAppearanceRight, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
No set reaches 0x778CA4 (CVidFont::~CVidFont).
"""
import world

CASE = world.case(0x778C50, 151, 'CUIControlButtonCharacterAppearanceRight', 'CUIControlButtonCharacterAppearanceRight::~CUIControlButtonCharacterAppearanceRight')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
