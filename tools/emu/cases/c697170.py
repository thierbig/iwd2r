"""0x697170 CUIControlScrollBarWorldContainer::OnScroll, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 24 of the 41
basic blocks of the original.
No set reaches the assertions at 0x697185, 0x6971AD, 0x6971FB, 0x697259,
0x6972BD, 0x697323. No set reaches 0x697211, 0x69727E, 0x697320, 0x69733C,
0x69734F.
"""
import world

CASE = world.case(0x697170, 516, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 53}},
    'draw-1': {'seed': 3, 'set': {'this.m_nID': 52}},
    'draw-2': {'seed': 4, 'set': {'this.m_nID': 52}},
    'draw-3': {'seed': 6, 'set': {'this.m_nID': 52}},
    'draw-4': {'seed': 9, 'set': {'this.m_nID': 52}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
