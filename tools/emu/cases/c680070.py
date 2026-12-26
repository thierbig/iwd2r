"""0x680070 CUIControlScrollBarStoreStore::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x680085, 0x6800CE, 0x680104, 0x68012B.
"""
import world

CASE = world.case(0x680070, 240, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 9,
        'this.field_144': 3,
        'this.field_142': 10,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 7,
        'this.field_144': 0,
        'this.field_142': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pEngineStore.m_lStoreItems.count': 1,
        'this.field_144': 3,
        'this.field_142': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
