"""0x67FE50 CUIControlScrollBarStoreStore::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus three hand-steered sets; they reach 14 of the 19
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x67FE50, 248, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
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
