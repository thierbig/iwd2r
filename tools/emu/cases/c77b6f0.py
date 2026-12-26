"""0x77B6F0 CUIControlButton85C3BC::OnLButtonDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77B6F0, 61, 'CUIControlButton85C3BC', 'CUIControlButton85C3BC::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
