"""0x4E5270 CUIControlScrollBar::NeedRender, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 9
basic blocks of the original.
No set reaches 0x4E5290, 0x4E529B, 0x4E529F.
"""
import world

CASE = world.case(0x4E5270, 64, 'CUIControlScrollBar', 'CUIControlScrollBar::NeedRender')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
