"""0x680220 CUIControlScrollBarStoreIdentify::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x680234, 0x6802AA, 0x6802D2.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
