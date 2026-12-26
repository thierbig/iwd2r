"""0x4E1860 CUIControlEditMultiLineScroller::CUIControlEditMultiLineScroller, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
Every block is reached.

Without the fix (commit 5c275ba02) the sets draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x4E1860, 73, 'CUIControlEditMultiLineScroller', 'CUIControlEditMultiLineScroller::CUIControlEditMultiLineScroller')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
