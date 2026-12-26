"""0x77AC40 CUIControlPortraitGeneral::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77AC40, 168, 'CUIControlPortraitGeneral', 'CUIControlPortraitGeneral::Render')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
