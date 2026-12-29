"""0x621EA0 CUIControlButtonCharGenSubRaceSelection::~CUIControlButtonCharGenSubRaceSelection, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x621EA0, 151, 'CUIControlButtonCharGenSubRaceSelection', 'CUIControlButtonCharGenSubRaceSelection::~CUIControlButtonCharGenSubRaceSelection')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'this.m_pText': 0}, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-3': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
