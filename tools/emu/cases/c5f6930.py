"""0x5F6930 CUIControlScrollBarCharacterFeats::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x5F6943, 0x5F698D.
"""
import world

CASE = world.case(0x5F6930, 148, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
