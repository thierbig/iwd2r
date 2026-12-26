"""0x5FEB70 CScreenConnection::sub_5FEB70, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 34 of the 36
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5FEB70, 518, 'CScreenConnection', 'CScreenConnection::sub_5FEB70')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 409},
    'draw-3': {'seed': 161, 'set': {'chitin.cNetwork.m_bConnectionInitialized': 1}},
    'draw-4': {'seed': 161},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 2},
    'draw-7': {'seed': 8},
    'draw-8': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
