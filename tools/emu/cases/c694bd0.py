"""0x694BD0 CScreenWorld::SetDialogTokens, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 97 of the 127
basic blocks of the original.
No set reaches 0x69502B, 0x695092 (CTlkTable::Fetch), 0x6950BD, 0x6950D9,
0x6950E0 (CTlkTable::Fetch), 0x6950FB, 0x695116, 0x69511D (CTlkTable::Fetch),
0x695138, 0x695154, 0x69515B (CTlkTable::Fetch), 0x695176, 0x695191, 0x695198
(CTlkTable::Fetch) and 16 further blocks.
"""
import world

CASE = world.case(0x694BD0, 2423, 'CScreenWorld', 'CScreenWorld::SetDialogTokens')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 328},
    'draw-7': {'seed': 5},
    'draw-8': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
