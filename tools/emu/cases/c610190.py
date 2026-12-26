"""0x610190 CScreenCreateChar::UpdateHatedRacePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 30 of the 39
basic blocks of the original.
No set reaches the assertions at 0x61022A, 0x6102E9, 0x610311, 0x610339.
"""
import world

CASE = world.case(0x610190, 520, 'CScreenCreateChar', 'CScreenCreateChar::UpdateHatedRacePanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'this.field_1624': 0}},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
