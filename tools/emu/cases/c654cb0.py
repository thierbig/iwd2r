"""0x654CB0 CScreenOptions::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 28 of the 38
basic blocks of the original.
No set reaches the assertions at 0x654CE7, 0x654D13, 0x654D75, 0x654D9E,
0x654DEE.
"""
import world

CASE = world.case(0x654CB0, 369, 'CScreenOptions', 'CScreenOptions::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
