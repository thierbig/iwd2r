"""0x6807E0 CUIControlScrollBarStoreGroup::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 14
basic blocks of the original.
No set reaches the assertions at 0x6807F4, 0x680866.
"""
import world

CASE = world.case(0x6807E0, 185, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScrollUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
