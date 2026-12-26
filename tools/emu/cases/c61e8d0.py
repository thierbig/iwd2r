"""0x61E8D0 CUIControlButtonCharGenColorChoice::~CUIControlButtonCharGenColorChoice, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x61E8D0, 237, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::~CUIControlButtonCharGenColorChoice')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0, 'this.m_pDecal': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_pText': 0, 'this.m_pPalette': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
