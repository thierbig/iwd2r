"""0x655B80 CScreenOptions::UpdateGraphicsPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 93 of the 121
basic blocks of the original.
No set reaches the assertions at 0x655BAB, 0x655BE1, 0x655C6B, 0x655D00,
0x655D7A, 0x655DF2, 0x655E6C, 0x655EA9, 0x655F01, 0x655F6D, 0x655FD8, 0x65600D,
0x65604E. No set reaches 0x655C0E, 0x655C97.
"""
import world

CASE = world.case(0x655B80, 1283, 'CScreenOptions', 'CScreenOptions::UpdateGraphicsPanel')

SETS = {
    'draw-0': {'seed': 27},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 17},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 13},
    'draw-5': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
