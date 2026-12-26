"""0x63DDF0 CScreenLoad::DismissPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 35
basic blocks of the original.
No set reaches the assertions at 0x63DE28, 0x63DE9A, 0x63DEF7.
"""
import world

CASE = world.case(0x63DDF0, 338, 'CScreenLoad', 'CScreenLoad::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
