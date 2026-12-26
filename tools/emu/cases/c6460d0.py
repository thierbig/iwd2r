"""0x6460D0 CUIControlButtonMapNote::CUIControlButtonMapNote, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.

Without the fix (commit fa26d04c9) the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x6460D0, 150, 'CUIControlButtonMapNote', 'CUIControlButtonMapNote::CUIControlButtonMapNote')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
