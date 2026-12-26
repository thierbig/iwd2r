"""0x5F94C0 CUIControlScrollbarCharacter5F9410::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 13
basic blocks of the original.
No set reaches the assertions at 0x5F94D3, 0x5F953F. No set reaches 0x5F950B.
"""
import world

CASE = world.case(0x5F94C0, 177, 'CUIControlScrollbarCharacter5F9410', 'CUIControlScrollbarCharacter5F9410::OnScrollDown')

SETS = {
    'draw-0': {'seed': 20, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 30,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 5,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 5,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineCharacter.field_1852': 1,
        'chitin.m_pEngineCharacter.field_184E': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
