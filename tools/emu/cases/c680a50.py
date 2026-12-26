"""0x680A50 CUIControlScrollBarStoreGroup::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 18
basic blocks of the original.
No set reaches the assertions at 0x680A68, 0x680AC5, 0x680AFF.
"""
import world

CASE = world.case(0x680A50, 230, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
