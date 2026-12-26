"""0x680510 CUIControlScrollBarStoreIdentify::OnPageDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
No set reaches the assertions at 0x680528, 0x68058A, 0x6805C4, 0x6805EB.
"""
import world

CASE = world.case(0x680510, 275, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
    }},
    'draw-2': {'seed': 2, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
    }},
    'draw-4': {'seed': 4, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
