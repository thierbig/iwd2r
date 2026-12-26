"""0x66E0D0 CUIControlScrollBarSpellbookKnownSpells::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x66E0E3.
"""
import world

CASE = world.case(0x66E0D0, 76, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 5}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
