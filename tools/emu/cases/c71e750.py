"""0x71E750 CUIControlButtonInventoryAppearance::OnMouseMove, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 1 of the 1
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x71E750, 3, 'CUIControlButtonInventoryAppearance', 'CUIControlButtonInventoryAppearance::OnMouseMove')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
