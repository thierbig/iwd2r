"""0x60D950 CScreenCreateChar::UpdateSubRacePanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 133 of the 144
basic blocks of the original.
null-createchar pins chitin.m_pEngineCreateChar 0 so the fifth head
assert fires (0x60DA45, InfScreenCreateChar.cpp 3913).
Still unreached: the GetControl NULL asserts at 0x60D9CC, 0x60D9E8,
0x60DA04, 0x60DA24 (arg0.m_lControls is a std::list - blocked layout,
no legal pin) and the subrace-table fallback pair 0x60DDEF, 0x60DDF3
(steered by the loaded m_tSubRace table dims and unnamed CInfGame
bounds at +0x138c/+0x138e, not by pins).
"""
import world

CASE = world.case(0x60D950, 1802, 'CScreenCreateChar', 'CScreenCreateChar::UpdateSubRacePanel')

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 16},
    'draw-2': {'seed': 17},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 66},
    'draw-5': {'seed': 2, 'set': {'arg1.m_startTypeAI.m_nSubRace': 2}},
    'draw-6': {'seed': 31},
    'draw-7': {'seed': 35},
    # chitin->m_pEngineCreateChar NULL: the fifth head assert (0xf49,
    # InfScreenCreateChar.cpp 3913) fires right after the GetControl guards.
    'null-createchar': {'seed': 3, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
