"""0x66E0D0 CUIControlScrollBarSpellbookKnownSpells::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
draw-3 plants chitin.m_pEngineSpellbook = 0 to fire the
pSpellbook-NULL assertion at 0x66E0E3 (id 0xf9e push = __LINE__ 3998),
which plain draws never reach. The last miss 0x66E0F8 is the dead
add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66E0D0, 76, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 5}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 1}},
    'draw-3': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
