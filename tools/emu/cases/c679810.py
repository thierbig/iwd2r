"""0x679810 CScreenStore::BuyContainerBagItems, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 106 of the 135
basic blocks of the original.
"""
import world

CASE = world.case(0x679810, 1898, 'CScreenStore', 'CScreenStore::BuyContainerBagItems')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 12, 'set': {'GetServerStore#1.ret': 0}},
    'draw-5': {'seed': 12, 'set': {'this.m_pStore': None}},
    'draw-6': {'seed': 12, 'set': {
        'this.m_nSelectedCharacter': 1,
        'this.m_lStoreItems.count': 3,
        'new#2.0x18': 65534,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
