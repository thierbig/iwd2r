"""0x67FC60 CUIControlScrollBarStoreStore::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x67FC74, 0x67FCEA, 0x67FD12.
"""
import world

CASE = world.case(0x67FC60, 230, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
    'draw-1': {'seed': 6, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 1,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
