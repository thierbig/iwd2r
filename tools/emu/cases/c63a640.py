"""0x63A640 CScreenKeymaps::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 4
basic blocks of the original.
No set reaches 0x63A646, 0x63A64A.
"""
import world

CASE = world.case(0x63A640, 18, 'CScreenKeymaps', 'CScreenKeymaps::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
