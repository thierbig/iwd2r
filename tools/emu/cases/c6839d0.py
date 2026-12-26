"""0x6839D0 CUIControlButtonStoreBuyDrinksDrink::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 14
basic blocks of the original.
No set reaches the assertion at 0x6839FB.
"""
import world

CASE = world.case(0x6839D0, 208, 'CUIControlButtonStoreBuyDrinksDrink', 'CUIControlButtonStoreBuyDrinksDrink::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
