"""0x632050 CUIControlButtonInventoryColor::~CUIControlButtonInventoryColor, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x632050, 237, 'CUIControlButtonInventoryColor', 'CUIControlButtonInventoryColor::~CUIControlButtonInventoryColor')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pDecal': 0, 'this.m_pPalette': 0, 'this.m_pText': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
