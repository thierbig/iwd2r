"""0x5ECC60 CUIControlButtonCharacterBiographyClear::CUIControlButtonCharacterBiographyClear, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5ECC60, 135, 'CUIControlButtonCharacterBiographyClear', 'CUIControlButtonCharacterBiographyClear::CUIControlButtonCharacterBiographyClear')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
