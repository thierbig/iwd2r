"""0x4E6160 CUIControlButtonScrollBar::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
No set reaches 0x4E61A0.
"""
import world

CASE = world.case(0x4E6160, 137, 'CUIControlButtonScrollBar', 'CUIControlButtonScrollBar::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 622},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 0, 'set': {'OnLButtonDown#0.ret': 1, 'this.m_nDirection': 1}},
    'draw-5': {'seed': 0, 'set': {'OnLButtonDown#0.ret': 11, 'this.m_nDirection': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
