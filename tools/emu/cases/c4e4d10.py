"""0x4E4D10 CUIControlScrollBar::InvalidateRect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E4D10, 156, 'CUIControlScrollBar', 'CUIControlScrollBar::InvalidateRect')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
