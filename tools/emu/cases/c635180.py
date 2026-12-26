"""0x635180 CUIControlPortraitInventory::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches 0x6351D2 (CUIControlPortraitGeneral::OnLButtonClick), 0x6351EF.
"""
import world

CASE = world.case(0x635180, 125, 'CUIControlPortraitInventory', 'CUIControlPortraitInventory::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
