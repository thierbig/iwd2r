"""0x66FCF0 CScreenStart::DismissPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 31
basic blocks of the original.
No set reaches the assertions at 0x66FD27, 0x66FD99, 0x66FDF7.
"""
import world

CASE = world.case(0x66FCF0, 300, 'CScreenStart', 'CScreenStart::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
