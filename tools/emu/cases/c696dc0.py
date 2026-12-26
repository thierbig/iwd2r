"""0x696DC0 CUIControlScrollBarWorldContainer::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 43
basic blocks of the original.
No set reaches the assertions at 0x696DD5, 0x696DFD, 0x696E23, 0x696E89,
0x696EED, 0x696F29. No set reaches 0x696E61, 0x696EAE, 0x696F26, 0x696F42,
0x696F55.
"""
import world

CASE = world.case(0x696DC0, 442, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::OnScrollUp', skip=('CInfGame::GetNumGroundSlots', 'CInfGame::GetNumGroundSlots'))

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 53, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 52, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-2': {'seed': 7, 'set': {'this.m_nID': 40, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-3': {'seed': 3, 'set': {'this.m_nID': 52, 'chitin.m_pObjectGame.m_iContainer': 5}},
    'draw-4': {'seed': 4, 'set': {'this.m_nID': 52, 'chitin.m_pObjectGame.m_iContainer': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
