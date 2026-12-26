"""0x63A100 CScreenKeymaps::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 39
basic blocks of the original.
No set reaches the assertions at 0x63A137, 0x63A19B, 0x63A1DB, 0x63A238.
"""
import world

CASE = world.case(0x63A100, 381, 'CScreenKeymaps', 'CScreenKeymaps::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
