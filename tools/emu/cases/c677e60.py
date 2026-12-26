"""0x677E60 CScreenStore::IsBuyItemButtonClickable, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 33 of the 39
basic blocks of the original.
"""
import world

CASE = world.case(0x677E60, 481, 'CScreenStore', 'CScreenStore::IsBuyItemButtonClickable', ret='truth')

SETS = {
    'draw-0': {'seed': 12, 'set': {'this.m_pBag': 0}},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 698, 'set': {'this.m_pBag': 0}},
    'draw-4': {'seed': 12, 'set': {'this.m_pBag': 0, 'GetShare#0.ret': 1}},
    'draw-5': {'seed': 12, 'set': {'this.m_pBag': 0, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-6': {'seed': 12, 'set': {'this.m_pBag': 0, 'this.m_lStoreItems.n2.data.m_bSelected': 1}},
    'draw-7': {'seed': 12, 'set': {
        'this.m_lStoreItems.n1.data.m_bSelected': 1,
        'this.m_lStoreItems.n0.data.m_nCount': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
