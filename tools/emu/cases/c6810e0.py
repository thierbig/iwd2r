"""0x6810E0 CUIControlScrollBarStoreSpell::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x6810F5, 0x68113E, 0x681174, 0x68119B.
"""
import world

CASE = world.case(0x6810E0, 240, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_nTopSpellItem': 5,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
