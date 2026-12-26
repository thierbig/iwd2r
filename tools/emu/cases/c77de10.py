"""0x77DE10 CUIControlButton77DCC0::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77DE10, 300, 'CUIControlButton77DCC0', 'CUIControlButton77DCC0::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
