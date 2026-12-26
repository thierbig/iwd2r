"""0x4B0490 CGameEffectResurrect::ApplyEffect, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 99 of the 132
basic blocks of the original (the rest are exe assert-failure arms).
draw-10 is the set that exposed the missing field_22 clear on resurrect
(0x4B0682/0x4B07F6/0x4B0A8E store the animation DWORD-wide).
"""
import world

CASE = world.case(0x4B0490, 2100, 'CGameEffectResurrect', 'CGameEffectResurrect::ApplyEffect', real=('CGameObject::GetAIType', 'CGameObject::GetPos'), clean=True)

SETS = {
    'draw-0': {'seed': 15, 'set': {
        'arg0.m_typeAI.m_nGender': 2,
        'arg0.m_typeAI.m_nRace': 5,
        'GetBestClass#0.ret': 2,
        'arg0.m_tempStats.m_generalState': 2176,
        'this.m_dwFlags': 43,
        'arg0.m_animation.m_animation.m_animationID': 24832,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-1': {'seed': 13, 'set': {
        'arg0.m_typeAI.m_nGender': 1,
        'arg0.m_typeAI.m_nRace': 3,
        'GetBestClass#0.ret': 4,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 43,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0.m_typeAI.m_nGender': 2,
        'arg0.m_typeAI.m_nRace': 1,
        'GetBestClass#0.ret': 11,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 24576,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-3': {'seed': 16, 'set': {
        'arg0.m_typeAI.m_nGender': 1,
        'arg0.m_typeAI.m_nRace': 4,
        'GetBestClass#0.ret': 2,
        'arg0.m_tempStats.m_generalState': 0,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-4': {'seed': 18, 'set': {
        'arg0.m_typeAI.m_nGender': 2,
        'arg0.m_typeAI.m_nRace': 6,
        'GetBestClass#0.ret': 0,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-5': {'seed': 14, 'set': {
        'arg0.m_typeAI.m_nGender': 2,
        'arg0.m_typeAI.m_nRace': 5,
        'GetBestClass#0.ret': 5,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 24832,
        'arg0.m_baseStats.field_22': 0,
        'arg0.m_animation.m_animation': 0,
    }},
    'draw-6': {'seed': 0, 'set': {
        'arg0.m_typeAI.m_nGender': 3,
        'arg0.m_typeAI.m_nRace': 2,
        'GetBestClass#0.ret': 7,
        'arg0.m_tempStats.m_generalState': 0,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-7': {'seed': 10, 'set': {
        'arg0.m_typeAI.m_nGender': 1,
        'arg0.m_typeAI.m_nRace': 7,
        'GetBestClass#0.ret': 10,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 43,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-8': {'seed': 2, 'set': {
        'arg0.m_typeAI.m_nGender': 1,
        'arg0.m_typeAI.m_nRace': 2,
        'GetBestClass#0.ret': 3,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 24832,
        'arg0.m_baseStats.field_22': 0,
    }},
    'draw-9': {'seed': 0, 'set': {
        'arg0.m_typeAI.m_nGender': 1,
        'arg0.m_typeAI.m_nRace': 2,
        'GetBestClass#0.ret': 7,
        'arg0.m_tempStats.m_generalState': 2048,
        'this.m_dwFlags': 1,
        'arg0.m_animation.m_animation.m_animationID': 25104,
        'arg0.m_baseStats.field_22': 0,
    }},
    # Kept from the search: the only set that reaches the third animation arm
    # (0x4B0A8E) WITHOUT planting field_22, which is what exposed the missing
    # clear (exe stores the animation DWORD-wide at 0x4B0682/0x4B07F6/0x4B0A8E).
    'draw-10': {'seed': 13, 'set': {
        'arg0.m_typeAI.m_nRace': 3,
        'arg0.m_typeAI.m_nGender': 1,
        'GetBestClass#0.ret': 3,
        'UpdatePortrait#0.ret': 7,
        'arg0.m_tempStats.m_generalState': 4294967167,
        'chitin.cNetwork.m_nServiceProvider': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
