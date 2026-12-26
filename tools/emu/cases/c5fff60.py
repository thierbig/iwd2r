"""0x5FFF60 CScreenConnection::ResetProtocolPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 26 of the 30
basic blocks of the original.
No set reaches 0x600094, 0x6000A1, 0x6000AE, 0x6000BB.
"""
import world

CASE = world.case(0x5FFF60, 403, 'CScreenConnection', 'CScreenConnection::ResetProtocolPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 216},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 409},
    'draw-6': {'seed': 5, 'set': {'chitin.cNetwork.m_nServiceProvider': 4294967295}},
    'draw-7': {'seed': 16},
    'draw-8': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
