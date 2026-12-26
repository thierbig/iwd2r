"""0x667C60 CUIControlScrollBarSinglePlayerParties::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches the assertion at 0x667C73.
"""
import world

CASE = world.case(0x667C60, 75, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
