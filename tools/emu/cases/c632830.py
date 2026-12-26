"""0x632830 CUIControlButtonInventoryColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
No set reaches the assertion at 0x632844.
"""
import world

CASE = world.case(0x632830, 130, 'CUIControlButtonInventoryColorChoice', 'CUIControlButtonInventoryColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 608},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
