"""0x63F570 CUIControlScrollBarLoadGames::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 15
basic blocks of the original.
No set reaches the assertions at 0x63F583, 0x63F5D8, 0x63F606, 0x63F62E.
"""
import world

CASE = world.case(0x63F570, 241, 'CUIControlScrollBarLoadGames', 'CUIControlScrollBarLoadGames::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_142': 5,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
        'this.field_144': 1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_142': 5,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 0,
        'this.field_144': 1,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_142': 10,
        'chitin.m_pEngineLoad.m_nTopGameSlot': 1,
        'this.field_144': 3,
        'chitin.m_pEngineLoad.m_nNumGameSlots': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
