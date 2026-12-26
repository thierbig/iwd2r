"""0x4D23B0 CUIControlBase::CUIControlBase, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
No set reaches the assertion at 0x4D23EF.
"""
import world

CASE = world.case(0x4D23B0, 304, 'CUIControlBase', 'CUIControlBase::CUIControlBase')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
