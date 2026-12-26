"""0x5DA120 CScreenCharacter::ResetClassSelectionPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5DA120, 224, 'CScreenCharacter', 'CScreenCharacter::ResetClassSelectionPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
