"""0x4E51A0 CUIControlScrollBar::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E51A0, 73, 'CUIControlScrollBar', 'CUIControlScrollBar::OnScrollDown')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
