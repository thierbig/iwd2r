"""0x5ECA90 CUIControlButtonCharacterBiographyRevert::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 23 of the 27
basic blocks of the original.
No set reaches the assertions at 0x5ECAC8, 0x5ECAF0.
"""
import world

CASE = world.case(0x5ECA90, 456, 'CUIControlButtonCharacterBiographyRevert', 'CUIControlButtonCharacterBiographyRevert::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 525},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
