"""0x63F360 CUIControlScrollBarLoadGames::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 18
basic blocks of the original.
No set reaches the assertions at 0x63F373, 0x63F3CB, 0x63F3FA, 0x63F422.
"""
import world

CASE = world.case(0x63F360, 247, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnPageUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
    }},
    'draw-1': {'seed': 3, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 1,
        'arg0': 3,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 7,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 2,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineLoad.m_nNumGameSlots': 9,
        'arg0': 8,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 30,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
