"""0x5FFF60 CScreenConnection::ResetProtocolPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 23 of the 30
basic blocks of the original.
No set reaches 0x5FFFE0, 0x600012, 0x600087, 0x600094, 0x6000A1, 0x6000AE,
0x6000BB.
"""
import world

CASE = world.case(0x5FFF60, 403, 'CScreenConnection', 'CScreenConnection::ResetProtocolPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 2, 'set': {'UpdateHelp#0.ret': 3}},
    'draw-6': {'seed': 2, 'set': {'CBaldurChitin->GetIniFileName#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
