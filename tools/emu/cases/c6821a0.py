"""0x6821A0 CUIControlButtonStoreGroupItem::OnRButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 25
basic blocks of the original.
assert-11922 (chitin.m_pEngineStore = 0) fires assert 0x2E92 at
0x6821CB. item-type (panel 2, m_nID 20 + m_nTopGroupItem 5 - 13 = index
12 into 20 m_lGroupItems, m_pBag = 0) reaches the CItem::GetItemType
call at 0x68229B and the 0x3A compare at 0x6822A0.
Unreached: 0x6821E0/0x682235 are dead add esp,0x10 tails behind the
noreturn UtilAssert 0x780C00; 0x6822A6 (+ 0x6822AF via its jmp) need
GetItemType() == 0x3A, i.e. the pointed-to planted CScreenStoreItem's
type field, which pins cannot set (and 0x6822AF is then mid-TB
fall-through from 0x6822AD).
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
    'assert-11922': {'seed': 1, 'set': {'chitin.m_pEngineStore': 0}},
    'item-type': {'seed': 0, 'set': {
        'this.m_pPanel.m_nID': 2,
        'this.m_nID': 20,
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'chitin.m_pEngineStore.m_lGroupItems.count': 20,
        'chitin.m_pEngineStore.m_pBag': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
