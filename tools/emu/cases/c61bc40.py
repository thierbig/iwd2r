"""0x61BC40 CUIControlButtonCharGenClassSelection::CUIControlButtonCharGenClassSelection, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 20 of the 23
basic blocks of the original.
No set reaches 0x61BCFF, 0x61BD3B.
"""
import world

CASE = world.case(0x61BC40, 420, 'CUIControlButtonCharGenClassSelection', 'CUIControlButtonCharGenClassSelection::CUIControlButtonCharGenClassSelection')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 23},
    'draw-6': {'seed': 25},
    'draw-7': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 9}},
    'draw-9': {'seed': 8, 'set': {'this.m_nID': 4}},
    'draw-10': {'seed': 14},
    'draw-11': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
