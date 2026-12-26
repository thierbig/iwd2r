"""0x5DA490 CScreenCharacter::UpdateHatedRacePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 34 of the 46
basic blocks of the original.
No set reaches the assertions at 0x5DA531, 0x5DA5F8, 0x5DA61F, 0x5DA647,
0x5DA6A0. No set reaches 0x5DA6C3.
"""
import world

CASE = world.case(0x5DA490, 582, 'CScreenCharacter', 'CScreenCharacter::UpdateHatedRacePanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
