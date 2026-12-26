"""0x4E4F60 CUIControlScrollBar::OnMouseMove, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E4F60, 152, 'CUIControlScrollBar', 'CUIControlScrollBar::OnMouseMove')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
