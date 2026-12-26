"""0x680CD0 CUIControlScrollBarStoreSpell::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x680CE4, 0x680D5A, 0x680D82.
"""
import world

CASE = world.case(0x680CD0, 230, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'chitin.m_pEngineStore.m_lSpellItems.count': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
        'chitin.m_pEngineStore.m_lSpellItems.count': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
