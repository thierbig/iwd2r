"""0x4E5860 CUIControlScrollBar::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
No set reaches 0x4E58E1.
"""
import world

CASE = world.case(0x4E5860, 234, 'CUIControlScrollBar', 'CUIControlScrollBar::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 640},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
