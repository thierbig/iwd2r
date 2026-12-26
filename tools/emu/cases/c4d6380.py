"""0x4D6380 CUIControlSlider::OnLButtonUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D6380, 169, 'CUIControlSlider', 'CUIControlSlider::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
