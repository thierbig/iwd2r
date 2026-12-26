"""0x5FEB70 CScreenConnection::sub_5FEB70, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 28 of the 36
basic blocks of the original.
No set reaches 0x5FEC33, 0x5FEC42, 0x5FEC54 (CScreenConnection::SummonPopup),
0x5FEC5D, 0x5FEC66, 0x5FEC73.
"""
import world

CASE = world.case(0x5FEB70, 518, 'CScreenConnection', 'CScreenConnection::sub_5FEB70')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 529},
    'draw-3': {'seed': 529, 'set': {'chitin.cNetwork.m_bConnectionInitialized': 0}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 8},
    'draw-7': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
