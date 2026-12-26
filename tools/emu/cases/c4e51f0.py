"""0x4E51F0 CUIControlScrollBar::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E51F0, 45, 'CUIControlScrollBar', 'CUIControlScrollBar::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
