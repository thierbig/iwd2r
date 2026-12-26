"""0x5EEE70 CUIControlTextDisplayCharacterPortraits::OnItemSelected, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 11
basic blocks of the original.
No set reaches the assertion at 0x5EEE83. No set reaches 0x5EEEBC.
"""
import world

CASE = world.case(0x5EEE70, 118, 'CUIControlTextDisplayCharacterPortraits', 'CUIControlTextDisplayCharacterPortraits::OnItemSelected')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
