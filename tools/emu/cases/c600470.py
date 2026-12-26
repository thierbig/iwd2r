"""0x600470 CScreenConnection::ResetPlayerNamePanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 22 of the 28
basic blocks of the original.
No set reaches the assertions at 0x6004B3, 0x6004DA, 0x6005AB.
"""
import world

CASE = world.case(0x600470, 394, 'CScreenConnection', 'CScreenConnection::ResetPlayerNamePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 199},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
