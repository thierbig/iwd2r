"""0x5EEBD0 CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
No set reaches the assertion at 0x5EEC25.
"""
import world

CASE = world.case(0x5EEBD0, 225, 'CUIControlButtonCharacterCustomizeMenu', 'CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 23},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
