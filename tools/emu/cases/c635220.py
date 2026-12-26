"""0x635220 CUIControlPortraitInventory::OnLButtonDoubleClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 8
basic blocks of the original.
No set reaches 0x635251, 0x63525E, 0x635267.
"""
import world

CASE = world.case(0x635220, 76, 'CUIControlPortraitInventory', 'CUIControlPortraitInventory::OnLButtonDoubleClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
