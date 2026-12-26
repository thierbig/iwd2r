"""0x680630 CUIControlScrollBarStoreIdentify::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x680645, 0x68068E, 0x6806C4, 0x6806EB.
"""
import world

CASE = world.case(0x680630, 240, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_144': 1,
        'this.field_142': 5,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_144': 0,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_144': 1,
        'this.field_142': 5,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 2,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 7,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
