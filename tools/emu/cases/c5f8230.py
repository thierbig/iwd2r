"""0x5F8230 CUIControlScrollBarCharacterSkills::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x5F8243, 0x5F82A0.
"""
import world

CASE = world.case(0x5F8230, 167, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 10,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_144': 0,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
