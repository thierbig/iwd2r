"""0x682C00 CUIControlButtonStoreStoreSpell::OnRButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
No set reaches the assertion at 0x682C2B.

Without the fix (0x682CA1, the list of spells instead of the list of items) the
sets draw-0, draw-2, draw-3 differ.
"""
import world

CASE = world.case(0x682C00, 267, 'CUIControlButtonStoreStoreSpell', 'CUIControlButtonStoreStoreSpell::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_pPanel.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'this.m_nID': 9,
        'chitin.m_pEngineStore.m_lSpellItems.count': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 1,
    }},
    'draw-1': {'seed': 10, 'set': {
        'this.m_pPanel.m_nID': 4,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'this.m_nID': 11,
        'chitin.m_pEngineStore.m_lSpellItems.count': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 3,
    }},
    'draw-2': {'seed': 13, 'set': {
        'this.m_pPanel.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'this.m_nID': 8,
        'chitin.m_pEngineStore.m_lSpellItems.count': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 0,
    }},
    'draw-3': {'seed': 15, 'set': {
        'this.m_pPanel.m_nID': 5,
        'chitin.m_pEngineStore.m_nTopSpellItem': 0,
        'this.m_nID': 9,
        'chitin.m_pEngineStore.m_lSpellItems.count': 3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
