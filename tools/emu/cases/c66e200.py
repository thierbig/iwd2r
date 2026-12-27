"""0x66E200 CUIControlScrollBarSpellbookKnownSpells::OnPageDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.  draw-5 plants chitin.m_pEngineSpellbook
= 0 to fire the pSpellbook-NULL assertion at 0x66E214 (id 0xfe9,
__LINE__ 4073), which plain draws never reach.  The last miss 0x66E229
is the dead add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
draw-6 pins arg0 = 0x10003: the original masks the incoming nLines
with and 0xffff at 0x66E230 (step 3), ours took min(0x10003, 7) = 7;
that DIFF fixed src.
"""
import world

CASE = world.case(0x66E200, 122, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
    'draw-6': {'seed': 6, 'set': {'arg0': 65539,
                                  'chitin.m_pEngineSpellbook.m_nNumKnownSpells': 60,
                                  'chitin.m_pEngineSpellbook.m_nTopKnownSpell': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
