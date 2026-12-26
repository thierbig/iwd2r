"""0x67EBB0 CUIControlButtonStoreBarDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
No set reaches the assertion at 0x67EBC1. No set reaches 0x67EBD6.
"""
import world

CASE = world.case(0x67EBB0, 137, 'CUIControlButtonStoreBarDone', 'CUIControlButtonStoreBarDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 864},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
