"""0x65D1A0 CScreenSave::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 35 of the 46
basic blocks of the original.
No set reaches the assertions at 0x65D1D8, 0x65D24A, 0x65D2A7, 0x65D304,
0x65D32B. No set reaches 0x65D2ED.
"""
import world

CASE = world.case(0x65D1A0, 439, 'CScreenSave', 'CScreenSave::DismissPopup')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
