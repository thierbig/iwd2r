"""0x622580 CUIControlButtonCharGenBiographyClear::CUIControlButtonCharGenBiographyClear, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x6225D5.
"""
import world

CASE = world.case(0x622580, 175, 'CUIControlButtonCharGenBiographyClear', 'CUIControlButtonCharGenBiographyClear::CUIControlButtonCharGenBiographyClear')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
