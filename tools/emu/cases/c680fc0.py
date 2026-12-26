"""0x680FC0 CUIControlScrollBarStoreSpell::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
No set reaches the assertions at 0x680FD8, 0x68103A, 0x681074, 0x68109B.
"""
import world

CASE = world.case(0x680FC0, 275, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 3,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 1,
    }},
    'draw-1': {'seed': 2, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0': 3,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 1,
    }},
    'draw-3': {'seed': 3, 'set': {
        'arg0': 3,
        'chitin.m_pEngineStore.m_nTopSpellItem': 0,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
