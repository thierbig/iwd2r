"""0x673D20 CScreenStore::ResetMainPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 51 of the 63
basic blocks of the original.
No set reaches the assertions at 0x673DA8, 0x673DCE, 0x673EA1, 0x673F90. No set
reaches 0x673E04, 0x673E39, 0x673EE5.
"""
import world

CASE = world.case(0x673D20, 662, 'CScreenStore', 'CScreenStore::ResetMainPanel')

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'this.m_pMainPanel.m_nID': 2,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 2,
        'this.m_lIdentifyItems.count': 1,
        'this.m_lSpellItems.count': 1,
    }},
    'draw-1': {'seed': 4, 'set': {
        'this.m_pMainPanel.m_nID': 4,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 1,
        'this.m_lIdentifyItems.count': 2,
        'this.m_lSpellItems.count': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_pMainPanel.m_nID': 5,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 1,
        'this.m_lIdentifyItems.count': 1,
        'this.m_lSpellItems.count': 2,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.m_pMainPanel.m_nID': 8,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 1,
        'this.m_lIdentifyItems.count': 1,
        'this.m_lSpellItems.count': 2,
    }},
    'draw-4': {'seed': 2, 'set': {
        'this.m_pMainPanel.m_nID': 4,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 0,
        'this.m_lIdentifyItems.count': 0,
        'this.m_lSpellItems.count': 0,
    }},
    'draw-5': {'seed': 5, 'set': {
        'this.m_pMainPanel.m_nID': 7,
        'this.m_lStoreItems.count': 0,
        'this.m_lGroupItems.count': 0,
        'this.m_lIdentifyItems.count': 0,
        'this.m_lSpellItems.count': 2,
    }},
    'draw-6': {'seed': 0, 'set': {
        'this.m_pMainPanel.m_nID': 4,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 2,
        'this.m_lIdentifyItems.count': 0,
        'this.m_lSpellItems.count': 1,
        'this.m_pMainPanel': 0,
    }},
    'draw-7': {'seed': 0, 'set': {
        'this.m_pMainPanel.m_nID': 5,
        'this.m_lStoreItems.count': 2,
        'this.m_lGroupItems.count': 2,
        'this.m_lIdentifyItems.count': 0,
        'this.m_lSpellItems.count': 1,
    }},
    'draw-8': {'seed': 3, 'set': {
        'this.m_pMainPanel.m_nID': 5,
        'this.m_lStoreItems.count': 0,
        'this.m_lGroupItems.count': 0,
        'this.m_lIdentifyItems.count': 0,
        'this.m_lSpellItems.count': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
