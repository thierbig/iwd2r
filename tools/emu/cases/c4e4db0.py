"""0x4E4DB0 CUIControlScrollBar::OnLButtonDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
No set reaches 0x4E4E20.
"""
import world

CASE = world.case(0x4E4DB0, 265, 'CUIControlScrollBar', 'CUIControlScrollBar::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
