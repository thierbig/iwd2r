"""0x5F7FB0 CUIControlScrollBarCharacterSkills::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x5F7FC3, 0x5F800D.
"""
import world

CASE = world.case(0x5F7FB0, 148, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 5}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 2}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
