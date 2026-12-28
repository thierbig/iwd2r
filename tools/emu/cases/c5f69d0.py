"""0x5F69D0 CUIControlScrollBarCharacterFeats::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 11
basic blocks of the original.
assert-nocharacter (chitin.m_pEngineCharacter: 0) fires the
__LINE__ 17119 assert at 0x5F69E3.
skip-inc pins m_nTopFeat to 100 so the guard
(m_nTopFeat < FEAT_COUNT - FEAT_SLOTS, CScreenCharacter.cpp
OnScrollDown) is false and the jump enters 0x5F6A24 at its start
(the draw sets only fall through into it, which the census does not
count).
The other three missed blocks are unreachable by construction:
0x5F69F8, 0x5F6A4F are the dead `add esp, 0x10` tails behind the
noreturn UtilAssert (0x780C00) calls; 0x5F6A3A is the
UpdateScrollBar-inlined __LINE__ 17070 assert re-checking the same
g_pBaldurChitin->m_pEngineCharacter the entry assert already proved
non-NULL (InvalidateItems between the reads cannot null it).
"""
import world

CASE = world.case(0x5F69D0, 162, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 0}},
    'skip-inc': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 100}},
    'assert-nocharacter': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
