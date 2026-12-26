"""0x4E5950 CUIControlEditScrollBar::OnLButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E5950, 142, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 63},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
