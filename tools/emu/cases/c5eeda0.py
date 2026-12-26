"""0x5EEDA0 CUIControlButtonCharacterCustomizeMenu::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
No set reaches the assertion at 0x5EEDB3.
"""
import world

CASE = world.case(0x5EEDA0, 114, 'CUIControlButtonCharacterCustomizeMenu', 'CUIControlButtonCharacterCustomizeMenu::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
