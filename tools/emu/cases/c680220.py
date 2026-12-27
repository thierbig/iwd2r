"""0x680220 CUIControlScrollBarStoreIdentify::OnScrollUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus three hand-steered sets; they reach 12 of the 17
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x680220, 230, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
    }},
    'draw-1': {'seed': 4, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 1,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 7,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopIdentifyItem': -1,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
