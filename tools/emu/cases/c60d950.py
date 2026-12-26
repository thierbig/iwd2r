"""0x60D950 CScreenCreateChar::UpdateSubRacePanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 132 of the 144
basic blocks of the original.
No set reaches the assertions at 0x60D9CC, 0x60D9E8, 0x60DA04, 0x60DA24,
0x60DA45. No set reaches 0x60DDEF, 0x60DDF3.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
