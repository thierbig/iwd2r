"""0x619220 CUIControlButtonCharGenAbilitiesPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 26 of the 29
basic blocks of the original.
No set reaches the assertion at 0x61924C. No set reaches 0x61934A.
"""
import world

CASE = world.case(0x619220, 624, 'CUIControlButtonCharGenAbilitiesPlusMinus', 'CUIControlButtonCharGenAbilitiesPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nID': 18}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 24}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 23}},
    'draw-3': {'seed': 2, 'set': {'this.m_nID': 16}},
    'draw-4': {'seed': 10, 'set': {'this.m_nID': 21}},
    'draw-5': {'seed': 11, 'set': {'this.m_nID': 28}},
    'draw-6': {'seed': 17, 'set': {'this.m_nID': 27}},
    'draw-7': {'seed': 5, 'set': {'this.m_nID': 16}},
    'draw-8': {'seed': 13, 'set': {'this.m_nID': 22}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
