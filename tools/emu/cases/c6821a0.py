"""0x6821A0 CUIControlButtonStoreGroupItem::OnRButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 25
basic blocks of the original.
No set reaches the assertion at 0x6821CB. No set reaches 0x68229B
(CItem::GetItemType), 0x6822A0, 0x6822A6, 0x6822AF.
"""
import world

CASE = world.case(0x6821A0, 331, 'CUIControlButtonStoreGroupItem', 'CUIControlButtonStoreGroupItem::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_pPanel.m_nID': 4,
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'this.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
    }},
    'draw-1': {'seed': 230, 'set': {
        'this.m_pPanel.m_nID': 2,
        'chitin.m_pEngineStore.m_nTopGroupItem': 30,
        'this.m_nID': 2,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_pPanel.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'this.m_nID': 2,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.m_pPanel.m_nID': 2,
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'this.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_pPanel.m_nID': 4,
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'this.m_nID': 4,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 1,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 9,
        'chitin.m_pEngineStore.m_lGroupItems.count': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
