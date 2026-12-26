"""0x5E1DF0 CScreenCharacter::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 34
basic blocks of the original.
No set reaches the assertions at 0x5E1E2E, 0x5E1EAF, 0x5E1F0E. No set reaches
0x5E1E0E, 0x5E1E15.
"""
import world

CASE = world.case(0x5E1DF0, 341, 'CScreenCharacter', 'CScreenCharacter::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
