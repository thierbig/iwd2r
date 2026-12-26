"""0x636A30 CScreenJournal::OnPortraitLClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x636A30, 104, 'CScreenJournal', 'CScreenJournal::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
