"""0x61F220 CUIControlButtonCharGenAbilitiesHotArea::OnHotAreaClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 19 of the 22
basic blocks of the original.
No set reaches the assertion at 0x61F24C.
"""
import world

CASE = world.case(0x61F220, 494, 'CUIControlButtonCharGenAbilitiesHotArea', 'CUIControlButtonCharGenAbilitiesHotArea::OnHotAreaClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 33, 'this.m_pPanel.m_nID': 30}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 32, 'this.m_pPanel.m_nID': 33}},
    'draw-2': {'seed': 2, 'set': {'this.m_nID': 35, 'this.m_pPanel.m_nID': 35}},
    'draw-3': {'seed': 3, 'set': {'this.m_nID': 31, 'this.m_pPanel.m_nID': 34}},
    'draw-4': {'seed': 8, 'set': {'this.m_nID': 34, 'this.m_pPanel.m_nID': 32}},
    'draw-5': {'seed': 10, 'set': {'this.m_nID': 36, 'this.m_pPanel.m_nID': 36}},
    'draw-6': {'seed': 21, 'set': {'this.m_nID': 30, 'this.m_pPanel.m_nID': 33}},
    'draw-7': {'seed': 4, 'set': {'this.m_nID': 32, 'this.m_pPanel.m_nID': 34}},
    'draw-8': {'seed': 5, 'set': {'this.m_nID': 33, 'this.m_pPanel.m_nID': 31}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
