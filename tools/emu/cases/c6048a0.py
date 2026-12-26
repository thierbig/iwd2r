"""0x6048A0 CUIControlEditConnectionWithDefault::OnKeyDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x6048BE.

Without the fix (commit 250b5cc7e) the set draw-0 differs.
"""
import world

CASE = world.case(0x6048A0, 92, 'CUIControlEditConnectionWithDefault', 'CUIControlEditConnectionWithDefault::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
