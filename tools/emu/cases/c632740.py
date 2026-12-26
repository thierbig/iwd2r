"""0x632740 CUIControlButtonInventoryColorChoice::~CUIControlButtonInventoryColorChoice, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x632740, 237, 'CUIControlButtonInventoryColorChoice', 'CUIControlButtonInventoryColorChoice::~CUIControlButtonInventoryColorChoice')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pDecal': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_pText': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pPalette': 0}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
