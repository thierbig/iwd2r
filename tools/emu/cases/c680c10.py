"""0x680C10 CUIControlScrollBarStoreGroup::InvalidateItems, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 10
basic blocks of the original.
No set reaches the assertion at 0x680C38.
"""
import world

CASE = world.case(0x680C10, 157, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
