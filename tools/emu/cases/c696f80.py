"""0x696F80 CUIControlScrollBarWorldContainer::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 43
basic blocks of the original.
No set reaches the assertions at 0x696F95, 0x696FBD, 0x696FE3, 0x69705A,
0x6970BE, 0x697110. No set reaches 0x697021, 0x69707F, 0x69710D, 0x697129,
0x69713C.
"""
import world

CASE = world.case(0x696F80, 481, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnScrollDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-1': {'seed': 10, 'set': {'this.m_nID': 52, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-2': {'seed': 0, 'set': {'this.m_nID': 40, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-3': {'seed': 3, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-4': {'seed': 4, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
