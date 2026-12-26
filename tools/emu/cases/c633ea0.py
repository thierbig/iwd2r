"""0x633EA0 CUIControlButtonInventoryHistoryIcon::SetItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x633EA0, 103, 'CUIControlButtonInventoryHistoryIcon', 'CUIControlButtonInventoryHistoryIcon::SetItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 152},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
