"""0x4E4EC0 CUIControlScrollBar::OnLButtonUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
No set reaches 0x4E4F39, 0x4E4F42.
"""
import world

CASE = world.case(0x4E4EC0, 147, 'CUIControlScrollBar', 'CUIControlScrollBar::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 128},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
