"""0x61ACC0 CUIControlButtonCharGenAlignmentSelection::CUIControlButtonCharGenAlignmentSelection, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 17 of the 20
basic blocks of the original.
No set reaches 0x61AD40, 0x61AD71.
"""
import world

CASE = world.case(0x61ACC0, 304, 'CUIControlButtonCharGenAlignmentSelection', 'CUIControlButtonCharGenAlignmentSelection::CUIControlButtonCharGenAlignmentSelection')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 25},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 6}},
    'draw-6': {'seed': 12, 'set': {'this.m_nID': 9}},
    'draw-7': {'seed': 25, 'set': {'this.m_nID': 4}},
    'draw-8': {'seed': 11},
    'draw-9': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
