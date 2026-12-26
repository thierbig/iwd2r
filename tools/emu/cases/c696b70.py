"""0x696B70 CUIControlScrollBarWorldContainer::OnPageDown, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 40 of the 57
basic blocks of the original.
No set reaches the assertions at 0x696B8A, 0x696BB2, 0x696C0B, 0x696C7E,
0x696CE7, 0x696D5E. No set reaches 0x696C21, 0x696CA3, 0x696D5B, 0x696D77,
0x696D8A.
"""
import world

CASE = world.case(0x696B70, 578, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnPageDown')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_nID': 53}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 52}},
    'draw-2': {'seed': 8, 'set': {'this.m_nID': 53}},
    'draw-3': {'seed': 31, 'set': {'this.m_nID': 52}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 52}},
    'draw-5': {'seed': 4, 'set': {'this.m_nID': 53}},
    'draw-6': {'seed': 7, 'set': {'this.m_nID': 53}},
    'draw-7': {'seed': 1, 'set': {'this.m_nID': 52}},
    'draw-8': {'seed': 9, 'set': {'this.m_nID': 52}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
