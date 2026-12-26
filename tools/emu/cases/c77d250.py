"""0x77D250 CUIControlButtonGeneralJournal::CUIControlButtonGeneralJournal, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77D250, 115, 'CUIControlButtonGeneralJournal', 'CUIControlButtonGeneralJournal::CUIControlButtonGeneralJournal')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nNormalFrame': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_nNormalFrame': 5}},
    'draw-2': {'seed': 2, 'set': {'this.m_nNormalFrame': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
