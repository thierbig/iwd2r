"""0x61BED0 CUIControlButtonCharGenClassSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 47 of the 53
basic blocks of the original.
No set reaches the assertions at 0x61BFA2, 0x61C078, 0x61C0EB.
"""
import world

CASE = world.case(0x61BED0, 638, 'CUIControlButtonCharGenClassSelection', 'CUIControlButtonCharGenClassSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-1': {'seed': 6, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 14, 'set': {'this.m_nID': 7}},
    'draw-3': {'seed': 1, 'set': {'this.m_nID': 10}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 2}},
    'draw-5': {'seed': 4, 'set': {'this.m_nID': 9}},
    'draw-6': {'seed': 5, 'set': {'this.m_nID': 3}},
    'draw-7': {'seed': 10, 'set': {'this.m_nID': 12}},
    'draw-8': {'seed': 12, 'set': {'this.m_nID': 6}},
    'draw-9': {'seed': 16, 'set': {'this.m_nID': 8}},
    'draw-10': {'seed': 23, 'set': {'this.m_nID': 11}},
    'draw-11': {'seed': 1, 'set': {'this.m_nID': 10, 'GetDeny#0.ret': 5}},
    'draw-12': {'seed': 7, 'set': {'this.m_nID': 9}},
    'draw-13': {'seed': 8, 'set': {'this.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
