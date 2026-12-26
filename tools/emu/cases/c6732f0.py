"""0x6732F0 CScreenStore::ResetErrorPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 36
basic blocks of the original.
No set reaches the assertions at 0x6733C7, 0x673428, 0x673449. No set reaches
0x6734A6 (CSound::~CSound).
"""
import world

CASE = world.case(0x6732F0, 498, 'CScreenStore', 'CScreenStore::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'arg0.m_nID': 10}},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 11}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
