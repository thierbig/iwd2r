"""0x680B40 CUIControlScrollBarStoreGroup::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 13
basic blocks of the original.
No set reaches the assertions at 0x680B55, 0x680B9E, 0x680BD4.
"""
import world

CASE = world.case(0x680B40, 200, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 30,
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'this.field_142': 10,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 30,
        'this.field_144': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'this.field_142': 10,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 0,
        'this.field_142': 10,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
