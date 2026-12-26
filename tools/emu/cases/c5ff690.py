"""0x5FF690 CScreenConnection::UpdateProtocolPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 48 of the 67
basic blocks of the original.
No set reaches the assertions at 0x5FF6AD, 0x5FF6FC, 0x5FF7A5, 0x5FF7F5,
0x5FF8A8, 0x5FF8E4, 0x5FF91B. No set reaches 0x5FF7C2, 0x5FF854, 0x5FF873.
"""
import world

CASE = world.case(0x5FF690, 700, 'CScreenConnection', 'CScreenConnection::UpdateProtocolPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 32},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 8},
    'draw-6': {'seed': 19},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 4, 'set': {
        'SetSelected#0.ret': 4,
        'chitin.cNetwork.m_nTotalServiceProviders': 1,
        'this.m_nProtocol': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
