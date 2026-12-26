"""0x715BD0 CGameSprite::GetInnateQuickButtons, in a made-up world (tools/emu/world.py).

20 sets, found by the search in that module; they reach 159 of the 181
basic blocks of the original.
"""
import world

CASE = world.case(0x715BD0, 2411, 'CGameSprite', 'CGameSprite::GetInnateQuickButtons', real=('CAbilityId::CAbilityId',), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN279',
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_shapeshifts.m_pList.name': b'SPIN122',
    }},
    'draw-2': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN275',
        'sub_763150#1.ret': 0,
    }},
    'draw-3': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN276',
        'sub_763150#1.ret': 0,
    }},
    'draw-4': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN277',
        'sub_763150#0.ret': 0,
    }},
    'draw-5': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN278',
        'sub_763150#0.ret': 0,
    }},
    'draw-6': {'seed': 352},
    'draw-7': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'this.m_bAllowEffectListCall': 1,
    }},
    'draw-8': {'seed': 352},
    'draw-9': {'seed': 5},
    'draw-10': {'seed': 6},
    'draw-11': {'seed': 9, 'set': {'GetCasterLevel#0.ret': 2}},
    'draw-12': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbilityCount#1.ret': 2,
    }},
    'draw-13': {'seed': 9, 'set': {'GetAbility#3.ret.0x0': 262144, 'this.m_bAllowEffectListCall': 0}},
    'draw-14': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'this.m_shapeshifts.field_18': 0,
    }},
    'draw-15': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'this.m_innateSpells.m_List.items[0].field_8': 4294967295,
    }},
    'draw-16': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN276',
        'sub_763150#0.ret': 0,
    }},
    'draw-17': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN275',
        'sub_763150#0.ret': 0,
    }},
    'draw-18': {'seed': 9, 'set': {
        'GetAbility#1.ret': 17,
        'this.m_innateSpells.m_List.items.0x4': 2,
        'GetAbilityCount#1.ret': 2,
        'GetAbility#3.ret.0x0': 262144,
    }},
    'draw-19': {'seed': 9, 'set': {
        'GetAbility#1.ret': 17,
        'this.m_innateSpells.m_List.items.0x4': 2,
        'GetAbilityCount#1.ret': 2,
        'GetAbility#3.ret.0x0': 262144,
        'this.m_bAllowEffectListCall': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
