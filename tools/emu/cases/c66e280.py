"""0x66E280 CUIControlScrollBarSpellbookKnownSpells::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 6 of the 7
basic blocks of the original.
draw-4 plants chitin.m_pEngineSpellbook = 0 to fire the
pSpellbook-NULL assertion at 0x66E293 (id 0x1002, __LINE__ 4098),
which plain draws never reach.  The last miss 0x66E2A8 is the dead
add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
draw-5 pins field_144/field_142/m_nNumKnownSpells so the divided
position overflows 16 bits: that DIFF found the missing and 0xFFFF at
0x66E2E2, fixed in src (0x66E2E2 mask added to the m_nTopKnownSpell
store).
"""
import world

CASE = world.case(0x66E280, 119, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 9}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 3}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 20}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 60}},
    'draw-4': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
    'draw-5': {'seed': 5, 'set': {'this.field_144': 32767,
                                  'this.field_142': 1,
                                  'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 60}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
