"""0x67EE60 CUIControlButtonStoreBarPanel::Render, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
No set reaches the assertion at 0x67EEA2.
"""
import world

CASE = world.case(0x67EE60, 125, 'CUIControlButtonStoreBarPanel', 'CUIControlButtonStoreBarPanel::Render')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
