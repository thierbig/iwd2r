"""0x5D8A10 CScreenCharacter::ResetClassDescriptionPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
No set reaches the assertions at 0x5D8A38, 0x5D8A5F.
"""
import world

CASE = world.case(0x5D8A10, 316, 'CScreenCharacter', 'CScreenCharacter::ResetClassDescriptionPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
