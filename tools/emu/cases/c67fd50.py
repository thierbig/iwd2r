"""0x67FD50 CUIControlScrollBarStoreStore::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 11 of the 19
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x67FD50, 251, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 9,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 7,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': -1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
