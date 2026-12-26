"""0x5EE6D0 CUIControlScrollBarCharacterHatedRace::InvalidateItems, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 19
basic blocks of the original.
No set reaches the assertion at 0x5EE6FC.
"""
import world

CASE = world.case(0x5EE6D0, 322, 'CUIControlScrollBarCharacterHatedRace', 'CUIControlScrollBarCharacterHatedRace::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
