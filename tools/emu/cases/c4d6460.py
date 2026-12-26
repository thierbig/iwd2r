"""0x4D6460 CUIControlSlider::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D6460, 639, 'CUIControlSlider', 'CUIControlSlider::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 7},
    'draw-7': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
