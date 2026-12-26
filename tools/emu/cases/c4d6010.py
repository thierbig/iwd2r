"""0x4D6010 CUIControlSlider::OnMouseMove, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D6010, 266, 'CUIControlSlider', 'CUIControlSlider::OnMouseMove')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 3, 'set': {'this.m_nKnobJumpWidth': 1}},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
