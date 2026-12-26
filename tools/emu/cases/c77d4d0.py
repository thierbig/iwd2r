"""0x77D4D0 CUIControlButtonGeneralSpellbook::CUIControlButtonGeneralSpellbook, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77D4D0, 115, 'CUIControlButtonGeneralSpellbook', 'CUIControlButtonGeneralSpellbook::CUIControlButtonGeneralSpellbook')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nNormalFrame': 12}},
    'draw-1': {'seed': 1, 'set': {'this.m_nNormalFrame': 5}},
    'draw-2': {'seed': 2, 'set': {'this.m_nNormalFrame': 12}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
