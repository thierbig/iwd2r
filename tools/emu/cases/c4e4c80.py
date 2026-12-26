"""0x4E4C80 CUIControlScrollBar::AdjustScrollBar, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E4C80, 133, 'CUIControlScrollBar', 'CUIControlScrollBar::AdjustScrollBar')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 10, 'set': {'arg1': 1}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 0, 'set': {'arg2': 2, 'arg1': 6, 'this.field_146': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
