"""0x6507A0 CUIControlEditMultiPlayerChat::OnEditReturn, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.

Without the fix (commit fa26d04c9) the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x6507A0, 130, 'CUIControlEditMultiPlayerChat', 'CUIControlEditMultiPlayerChat::OnEditReturn')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
