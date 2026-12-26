"""0x601790 CScreenConnection::AutoStartInitialize, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x601790, 331, 'CScreenConnection', 'CScreenConnection::AutoStartInitialize')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 1, 'set': {'chitin.cNetwork.m_nTotalServiceProviders': 54}},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
