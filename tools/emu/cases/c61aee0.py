"""0x61AEE0 CUIControlButtonCharGenAlignmentSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 35 of the 39
basic blocks of the original.
No set reaches the assertions at 0x61AFC6, 0x61B04A.
"""
import world

CASE = world.case(0x61AEE0, 498, 'CUIControlButtonCharGenAlignmentSelection', 'CUIControlButtonCharGenAlignmentSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 9}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 4, 'set': {'this.m_nID': 2}},
    'draw-3': {'seed': 5, 'set': {'this.m_nID': 5}},
    'draw-4': {'seed': 7, 'set': {'this.m_nID': 6}},
    'draw-5': {'seed': 13, 'set': {'this.m_nID': 3}},
    'draw-6': {'seed': 23, 'set': {'this.m_nID': 10}},
    'draw-7': {'seed': 26, 'set': {'this.m_nID': 8}},
    'draw-8': {'seed': 34, 'set': {'this.m_nID': 7}},
    'draw-9': {'seed': 34, 'set': {'this.m_nID': 7, 'GetDeny#0.ret': 4}},
    'draw-10': {'seed': 3, 'set': {'this.m_nID': 4}},
    'draw-11': {'seed': 6, 'set': {'this.m_nID': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
