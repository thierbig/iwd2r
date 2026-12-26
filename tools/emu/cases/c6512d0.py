"""0x6512D0 CUIControlButtonOptionsRadio::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6512D0, 106, 'CUIControlButtonOptionsRadio', 'CUIControlButtonOptionsRadio::Render')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
