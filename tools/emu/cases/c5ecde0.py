"""0x5ECDE0 CUIControlButtonCharacterBiographyClear::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5ECDE0, 88, 'CUIControlButtonCharacterBiographyClear', 'CUIControlButtonCharacterBiographyClear::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.field_1B8': 0}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.field_1B8': 0}},
    'draw-2': {'seed': 4, 'set': {'chitin.m_pEngineCharacter.field_1B8': 0}},
    'draw-3': {'seed': 7, 'set': {'chitin.m_pEngineCharacter.field_1B8': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
