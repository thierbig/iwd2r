"""0x6808A0 CUIControlScrollBarStoreGroup::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
No set reaches the assertions at 0x6808B8, 0x680908, 0x680942.
"""
import world

CASE = world.case(0x6808A0, 215, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 0,
    }},
    'draw-1': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 7,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'chitin.m_pEngineStore.m_lGroupItems.count': 7,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
