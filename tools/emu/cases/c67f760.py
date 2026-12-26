"""0x67F760 CUIControlScrollBarStoreBuyDrinksDrink::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 19
basic blocks of the original.
No set reaches the assertions at 0x67F775, 0x67F805, 0x67F82C.
"""
import world

CASE = world.case(0x67F760, 263, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 106},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
