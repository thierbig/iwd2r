"""0x678110 CScreenStore::BuyStoreItems, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 132 of the 162
basic blocks of the original.

Ours asks a shop (any store but a bag, type 4) for the line with the identified
flag set (DEVIATION in the source), so the store is a bag in every set.
"""
import world

CASE = world.case(0x678110, 2021, 'CScreenStore', 'CScreenStore::BuyStoreItems')

SETS = {
    'draw-0': {'seed': 12, 'set': {'SwapItemPersonalInventory#0.ret': 2}},
    'draw-1': {'seed': 22},
    'draw-2': {'seed': 6, 'set': {'this.m_lStoreItems.count': 2}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 12, 'set': {'SwapItemPersonalInventory#0.ret': 2, 'chitin.cNetwork.m_bIsHost': 0}},
    'draw-6': {'seed': 2},
    'draw-7': {'seed': 23},
    'draw-8': {'seed': 6, 'set': {
        'chitin.m_pObjectGame.m_gameSave.m_nPartyGold': 1,
        'this.m_lStoreItems.count': 1,
    }},
}

for _set in SETS.values():
    _set.setdefault('set', {})['this.m_pStore.m_header.m_nStoreType'] = 4


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
