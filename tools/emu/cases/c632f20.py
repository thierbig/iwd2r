"""0x632F20 CUIControlScrollBarInventoryGround::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
No set reaches the assertions at 0x632F34, 0x632F5C.
"""
import world

CASE = world.case(0x632F20, 199, 'CUIControlScrollBarInventoryGround', 'CUIControlScrollBarInventoryGround::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
