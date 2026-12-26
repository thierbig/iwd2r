"""0x663A70 CScreenSinglePlayer::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 31 of the 38
basic blocks of the original.
No set reaches the assertions at 0x663B56, 0x663BBE, 0x663BDF.
"""
import world

CASE = world.case(0x663A70, 533, 'CScreenSinglePlayer', 'CScreenSinglePlayer::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 452},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 5}},
    'draw-4': {'seed': 452, 'set': {'CUIControlButton->SetText#1.ret': 6}},
    'draw-5': {'seed': 452, 'set': {'SetFireForget#0.ret': 3, 'CSound#0.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
