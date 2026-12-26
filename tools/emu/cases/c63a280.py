"""0x63A280 CScreenKeymaps::ResetErrorPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 24 of the 34
basic blocks of the original.
No set reaches the assertions at 0x63A2AA, 0x63A346, 0x63A3AE, 0x63A3CF. No set
reaches 0x63A2CF (CSound::CSound), 0x63A439 (CSound::~CSound).
"""
import world

CASE = world.case(0x63A280, 501, 'CScreenKeymaps', 'CScreenKeymaps::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 1}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 1}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
