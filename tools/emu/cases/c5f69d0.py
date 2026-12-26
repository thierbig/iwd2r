"""0x5F69D0 CUIControlScrollBarCharacterFeats::OnScrollDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 11
basic blocks of the original.
No set reaches the assertions at 0x5F69E3, 0x5F6A3A. No set reaches 0x5F6A24
(CUIControlScrollBarCharacterFeats::InvalidateItems).
"""
import world

CASE = world.case(0x5F69D0, 162, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 1}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopFeat': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
