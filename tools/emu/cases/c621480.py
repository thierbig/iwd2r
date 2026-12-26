"""0x621480 CUIControlTextDisplayCharGenPortraits::OnItemSelected, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 11
basic blocks of the original.
No set reaches the assertion at 0x621493. No set reaches 0x6214CE.
"""
import world

CASE = world.case(0x621480, 120, 'CUIControlTextDisplayCharGenPortraits', 'CUIControlTextDisplayCharGenPortraits::OnItemSelected')

SETS = {
    'draw-0': {'seed': 986},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
