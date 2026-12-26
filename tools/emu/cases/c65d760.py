"""0x65D760 CScreenSave::ResetErrorPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 36
basic blocks of the original.
No set reaches the assertions at 0x65D837, 0x65D89F, 0x65D8C0. No set reaches
0x65D92A (CSound::~CSound).
"""
import world

CASE = world.case(0x65D760, 518, 'CScreenSave', 'CScreenSave::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 3}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 14},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
