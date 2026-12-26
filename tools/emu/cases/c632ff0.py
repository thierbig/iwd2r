"""0x632FF0 CUIControlScrollBarInventoryGround::UpdateScrollBar, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 12
basic blocks of the original.
No set reaches the assertions at 0x633004, 0x63302C.
"""
import world

CASE = world.case(0x632FF0, 147, 'CUIControlScrollBarInventoryGround', 'CUIControlScrollBarInventoryGround::UpdateScrollBar')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
