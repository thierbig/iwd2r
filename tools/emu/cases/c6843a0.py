"""0x6843A0 CUIControlButtonStoreRequesterDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x6843B0.
"""
import world

CASE = world.case(0x6843A0, 51, 'CUIControlButtonStoreRequesterDone', 'CUIControlButtonStoreRequesterDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
