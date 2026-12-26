"""0x4E3D60 CUIControlTextDisplay::ScrollToBottom, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E3D60, 208, 'CUIControlTextDisplay', 'CUIControlTextDisplay::ScrollToBottom')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
