"""0x5F8050 CUIControlScrollBarCharacterSkills::OnScrollDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x5F8063, 0x5F8099.
"""
import world

CASE = world.case(0x5F8050, 129, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
