"""0x680DC0 CUIControlScrollBarStoreSpell::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 19
basic blocks of the original.
No set reaches the assertions at 0x680DD5, 0x680E29, 0x680E5F, 0x680E86.
"""
import world

CASE = world.case(0x680DC0, 251, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnScrollDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_lSpellItems.count': 7,
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
    }},
    'draw-1': {'seed': 5, 'set': {
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_lSpellItems.count': 7,
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_lSpellItems.count': 1,
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
