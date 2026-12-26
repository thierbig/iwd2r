"""0x5F8610 CUIControlButtonCharacterSkillsPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x5F8610, 572, 'CUIControlButtonCharacterSkillsPlusMinus', 'CUIControlButtonCharacterSkillsPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 17, 'GetSkillValue#0.ret': 65535}},
    'draw-1': {'seed': 13, 'set': {'GetSkillCost#0.ret': 3}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 0, 'set': {
        'this.m_nID': 17,
        'GetSkillValue#0.ret': 65535,
        'chitin.m_pEngineCharacter.m_nTopSkill': 19,
    }},
    'draw-5': {'seed': 0, 'set': {
        'this.m_nID': 17,
        'GetSkillValue#0.ret': 65535,
        'ReleaseDeny#0.ret': 1,
        'GetSkillId#0.ret': 0,
        'chitin.m_pEngineCharacter.m_storedSkills[11]': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
