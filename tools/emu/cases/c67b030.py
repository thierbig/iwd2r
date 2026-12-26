"""0x67B030 CScreenStore::sub_67B030, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 90 of the 113
basic blocks of the original.
"""
import world

CASE = world.case(0x67B030, 1540, 'CScreenStore', 'CScreenStore::sub_67B030')

SETS = {
    'draw-0': {'seed': 313},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 313, 'set': {
        'this.m_lStoreItems.n0.data.m_bSelected': 0,
        'this.m_lGroupItems.n0.data.m_bSelected': 1,
    }},
    'draw-5': {'seed': 313, 'set': {'SetUsageCount#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
