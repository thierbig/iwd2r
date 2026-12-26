"""0x5FFDF0 CScreenConnection::UpdateMissionPackPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 28 of the 38
basic blocks of the original.
No set reaches the assertions at 0x5FFE07, 0x5FFE2E, 0x5FFE64, 0x5FFE94,
0x5FFF26.
"""
import world

CASE = world.case(0x5FFDF0, 361, 'CScreenConnection', 'CScreenConnection::UpdateMissionPackPanel')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0, 'set': {'this.field_FB4': 2}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
