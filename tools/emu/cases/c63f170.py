"""0x63F170 CUIControlScrollBarLoadGames::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x63F183, 0x63F1CB, 0x63F1FA, 0x63F222.
"""
import world

CASE = world.case(0x63F170, 229, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 20,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_nTopGameSlot': 5,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 9,
    }},
    'draw-2': {'seed': 3, 'set': {
        'chitin.m_pEngineLoad.m_nTopGameSlot': 2,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
