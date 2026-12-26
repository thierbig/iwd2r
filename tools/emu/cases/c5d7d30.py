"""0x5D7D30 CScreenCharacter::UpdateAppearancePanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
No set reaches the assertion at 0x5D7D71. No set reaches 0x5D7E10.
"""
import world

CASE = world.case(0x5D7D30, 243, 'CScreenCharacter', 'CScreenCharacter::UpdateAppearancePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
