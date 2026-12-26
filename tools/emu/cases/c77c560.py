"""0x77C560 CUIControlEncumbrance::~CUIControlEncumbrance, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77C560, 170, 'CUIControlEncumbrance', 'CUIControlEncumbrance::~CUIControlEncumbrance')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
