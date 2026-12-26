"""0x63DF50 CScreenLoad::ResetErrorPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 24 of the 34
basic blocks of the original.
No set reaches the assertions at 0x63DF7A, 0x63E016, 0x63E07E, 0x63E09F. No set
reaches 0x63DF9F (CSound::CSound), 0x63E109 (CSound::~CSound).
"""
import world

CASE = world.case(0x63DF50, 501, 'CScreenLoad', 'CScreenLoad::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 1}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 1}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
