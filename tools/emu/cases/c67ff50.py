"""0x67FF50 CUIControlScrollBarStoreStore::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 15 of the 21
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x67FF50, 275, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopStoreItem': 0,
        'chitin.m_pEngineStore.m_lStoreItems.count': 7,
    }},
    'draw-2': {'seed': 4, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopStoreItem': 5,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
    'draw-3': {'seed': 2, 'set': {
        'arg0': 3,
        'chitin.m_pEngineStore.m_nTopStoreItem': 30,
        'chitin.m_pEngineStore.m_lStoreItems.count': 0,
    }},
    'draw-4': {'seed': 3, 'set': {
        'arg0': 3,
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 1,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopStoreItem': 0,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopStoreItem': -1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
