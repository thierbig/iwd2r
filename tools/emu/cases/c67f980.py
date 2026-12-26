"""0x67F980 CUIControlScrollBarStoreBuyDrinksDrink::OnPageDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 21
basic blocks of the original.
No set reaches the assertions at 0x67F998, 0x67FA39, 0x67FA61.
"""
import world

CASE = world.case(0x67F980, 287, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
