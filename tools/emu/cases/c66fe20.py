"""0x66FE20 CScreenStart::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 31 of the 38
basic blocks of the original.
No set reaches the assertions at 0x66FF15, 0x66FF7D, 0x66FF9E. No set reaches
0x66FE65.
"""
import world

CASE = world.case(0x66FE20, 548, 'CScreenStart', 'CScreenStart::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 2}},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 3}},
    'draw-5': {'seed': 7, 'set': {'CUIControlButton->SetText#1.ret': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
