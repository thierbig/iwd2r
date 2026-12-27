"""0x680310 CUIControlScrollBarStoreIdentify::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 13 of the 19
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x680310, 251, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
    }},
    'draw-2': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
    }},
    'draw-3': {'seed': 4, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 1,
    }},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
