"""0x696950 CUIControlScrollBarWorldContainer::OnPageUp, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 40 of the 57
basic blocks of the original.
No set reaches the assertions at 0x69696A, 0x696992, 0x6969EB, 0x696A4D,
0x696AB6, 0x696B17. No set reaches 0x696A01, 0x696A72, 0x696B14, 0x696B30,
0x696B43.
"""
import world

CASE = world.case(0x696950, 539, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnPageUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 53}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 52}},
    'draw-2': {'seed': 7, 'set': {'this.m_nID': 53}},
    'draw-3': {'seed': 9, 'set': {'this.m_nID': 52}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 53}},
    'draw-5': {'seed': 4, 'set': {'this.m_nID': 53}},
    'draw-6': {'seed': 6, 'set': {'this.m_nID': 52}},
    'draw-7': {'seed': 2, 'set': {'this.m_nID': 52}},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 52}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
