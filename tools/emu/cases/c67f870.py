"""0x67F870 CUIControlScrollBarStoreBuyDrinksDrink::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 19
basic blocks of the original.
No set reaches the assertions at 0x67F884, 0x67F911, 0x67F939.
"""
import world

CASE = world.case(0x67F870, 261, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
