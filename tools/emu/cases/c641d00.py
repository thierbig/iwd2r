"""0x641D00 CScreenMap::ResetErrorPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 38
basic blocks of the original.
No set reaches the assertions at 0x641D34, 0x641DE8, 0x641E49, 0x641E6A. No set
reaches 0x641EC7 (CSound::~CSound).
"""
import world

CASE = world.case(0x641D00, 515, 'CScreenMap', 'CScreenMap::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 50}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 3}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 4}},
    'draw-3': {'seed': 7, 'set': {'arg0.m_nID': 50}},
    'draw-4': {'seed': 9, 'set': {'arg0.m_nID': 50}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
