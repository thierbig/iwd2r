"""0x5F9430 CUIControlScrollbarCharacter5F9410::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x5F9443, 0x5F948D.
"""
import world

CASE = world.case(0x5F9430, 143, 'CUIControlScrollbarCharacter5F9410', 'CUIControlScrollbarCharacter5F9410::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 30,
        'chitin.m_pEngineCharacter.field_1852': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 2,
        'chitin.m_pEngineCharacter.field_1852': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 2,
        'chitin.m_pEngineCharacter.field_1852': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
