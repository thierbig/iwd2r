"""0x5D8300 CScreenCharacter::ResetCustomSoundsPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 23
basic blocks of the original.
No set reaches the assertions at 0x5D833D, 0x5D836A, 0x5D8391.
"""
import world

CASE = world.case(0x5D8300, 398, 'CScreenCharacter', 'CScreenCharacter::ResetCustomSoundsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
