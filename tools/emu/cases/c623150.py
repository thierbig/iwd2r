"""0x623150 CUIControlButtonCharGenFeatsPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 22 of the 24
basic blocks of the original.
No set reaches the assertion at 0x6231B7.
"""
import world

CASE = world.case(0x623150, 260, 'CUIControlButtonCharGenFeatsPlusMinus', 'CUIControlButtonCharGenFeatsPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nID': 23}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 19}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 20}},
    'draw-3': {'seed': 2, 'set': {'this.m_nID': 24}},
    'draw-4': {'seed': 5, 'set': {'this.m_nID': 35}},
    'draw-5': {'seed': 6, 'set': {'this.m_nID': 33}},
    'draw-6': {'seed': 7, 'set': {'this.m_nID': 14}},
    'draw-7': {'seed': 9, 'set': {'this.m_nID': 17}},
    'draw-8': {'seed': 20, 'set': {'this.m_nID': 27}},
    'draw-9': {'seed': 31, 'set': {'this.m_nID': 31}},
    'draw-10': {'seed': 33, 'set': {'this.m_nID': 29}},
    'draw-11': {'seed': 13, 'set': {'this.m_nID': 16}},
    'draw-12': {'seed': 30, 'set': {'this.m_nID': 15}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
