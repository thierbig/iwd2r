"""0x622C80 CUIControlScrollBarCharGenFeats::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 11
basic blocks of the original.
assert-nocreatechar (chitin.m_pEngineCreateChar: 0) fires the
__LINE__ 17168 assert at 0x622C93.
skip-inc pins m_nTopFeat to 100 so the guard
(m_nTopFeat < FEAT_COUNT - FEAT_SLOTS, CScreenCreateChar.cpp
OnScrollDown) is false and the jump enters 0x622CD4 at its start
(the draw sets only fall through into it, which the census does not
count).
The other three missed blocks are unreachable by construction:
0x622CA8, 0x622CFF are the dead `add esp, 0x10` tails behind the
noreturn UtilAssert (0x780C00) calls; 0x622CEA is the
UpdateScrollBar-inlined __LINE__ 17183 assert re-checking the same
g_pBaldurChitin->m_pEngineCreateChar the entry assert already proved
non-NULL (InvalidateItems between the reads cannot null it).
"""
import world

CASE = world.case(0x622C80, 162, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 2}},
    'skip-inc': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 100}},
    'assert-nocreatechar': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
