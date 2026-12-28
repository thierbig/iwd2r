"""0x61BC40 CUIControlButtonCharGenClassSelection::CUIControlButtonCharGenClassSelection, in a made-up world (tools/emu/world.py).

14 sets: the 12 draw sets found by the search plus m_nID 6 and m_nID 12,
the two arms of the exe's inlined GetClass jump table (m_nID-2, table
0x61bde4, 2..12 -> CAIOBJECTTYPE 1..11) no draw seed hit. Together they
reach 22 of the 23 basic blocks of the original; 0x61bd5a is the dead
`add esp,0x10` behind the noreturn UtilAssert 0x780c00 in the switch
default (push 0x3176 line 12662).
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
    'class-fighter': {'seed': 8, 'set': {'this.m_nID': 6}},
    'class-wizard': {'seed': 8, 'set': {'this.m_nID': 12}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
