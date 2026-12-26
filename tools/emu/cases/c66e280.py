"""0x66E280 CUIControlScrollBarSpellbookKnownSpells::OnScroll, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches the assertion at 0x66E293.
"""
import world

CASE = world.case(0x66E280, 119, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 9}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 3}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 20}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 60}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
