"""0x6202F0 CUIControlButtonCharGenMemorizedArcaneSpellSelection::~CUIControlButtonCharGenMemorizedArcaneSpellSelection, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6202F0, 151, 'CUIControlButtonCharGenMemorizedArcaneSpellSelection', 'CUIControlButtonCharGenMemorizedArcaneSpellSelection::~CUIControlButtonCharGenMemorizedArcaneSpellSelection')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
