"""0x4E5D70 CUIControlEditScrollBar::OnScrollButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E5D70, 69, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnScrollButtonUp')

SETS = {
    'draw-0': {'seed': 8, 'set': {'this.m_nTextDisplayID': 2}},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
