"""0x67ED50 CUIControlButtonStoreBarPanel::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 20
basic blocks of the original.
No set reaches the assertion at 0x67ED7B.
"""
import world

CASE = world.case(0x67ED50, 262, 'CUIControlButtonStoreBarPanel', 'CUIControlButtonStoreBarPanel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
