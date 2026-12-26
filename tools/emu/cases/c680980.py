"""0x680980 CUIControlScrollBarStoreGroup::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 16
basic blocks of the original.
No set reaches the assertions at 0x680994, 0x680A16.
"""
import world

CASE = world.case(0x680980, 203, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
