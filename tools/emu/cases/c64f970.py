"""0x64F970 CUIControlButtonMultiPlayerPortrait::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 33
basic blocks of the original.
No set reaches 0x64FA6C (CResRef::CResRef), 0x64FA7A, 0x64FA9A, 0x64FAF8.

Without the fix (commit f65b22356) the sets draw-0, draw-5, draw-6 differ.
"""
import world

CASE = world.case(0x64F970, 638, 'CUIControlButtonMultiPlayerPortrait', 'CUIControlButtonMultiPlayerPortrait::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 13},
    'draw-6': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
