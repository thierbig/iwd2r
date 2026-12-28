"""0x5F94C0 CUIControlScrollbarCharacter5F9410::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 13
basic blocks of the original.
assert-nocharacter (chitin.m_pEngineCharacter: 0) fires the
__LINE__ 19277 assert at 0x5F94D3.
The other four missed blocks are unreachable by construction:
0x5F94E8, 0x5F9554 are the dead `add esp, 0x10` tails behind the
noreturn UtilAssert (0x780C00) calls; 0x5F950B is the second arm of
min(top + 1, max - 11), dead because the enclosing guard
(top < max - 11, CScreenCharacter.cpp OnScrollDown) already
contradicts it; 0x5F953F is the UpdateScrollBar-inlined __LINE__
19222 assert re-checking the same g_pBaldurChitin->m_pEngineCharacter
the entry assert already proved non-NULL (UpdatePopupPanel between
the reads cannot null it).
"""
import world

CASE = world.case(0x5F94C0, 177, 'CUIControlScrollbarCharacter5F9410', 'CUIControlScrollbarCharacter5F9410::OnScrollDown')

SETS = {
    'draw-0': {'seed': 20, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 30,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 5,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 5,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 1,
    }},
    'assert-nocharacter': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
