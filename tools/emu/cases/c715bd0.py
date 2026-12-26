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
    }, 'fix': {}},
    'draw-1': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_shapeshifts.m_pList.name': b'SPIN122',
    }, 'fix': {}},
    'draw-2': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN275',
        'sub_763150#1.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN276',
        'sub_763150#1.ret': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN277',
        'sub_763150#0.ret': 0,
    }, 'fix': {}},
    'draw-5': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN278',
        'sub_763150#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'this.m_bAllowEffectListCall': 1,
    }, 'fix': {}},
    'draw-7': {'seed': 1, 'set': {'GetResObject#0.ret': 0}, 'fix': {}},
    'draw-8': {'seed': 352, 'fix': {}},
    'draw-9': {'seed': 5, 'fix': {}},
    'draw-10': {'seed': 6, 'fix': {}},
    'draw-11': {'seed': 9, 'set': {'GetCasterLevel#0.ret': 2}, 'fix': {}},
    'draw-12': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'this.m_bAllowEffectListCall': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'this.m_innateSpells.m_List.items[0].field_8': 4294967295,
    }, 'fix': {}},
    'draw-14': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbilityCount#1.ret': 2,
    }, 'fix': {}},
    'draw-15': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN276',
        'sub_763150#0.ret': 0,
    }, 'fix': {}},
    'draw-16': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN275',
        'sub_763150#0.ret': 0,
    }, 'fix': {}},
    'draw-17': {'seed': 1, 'set': {
        'GetAbilityCount#0.ret': 17,
        'GetCasterLevel#0.ret': 16,
        'GetAbility#1.ret.0x0': 262144,
        'this.m_shapeshifts.field_18': 0,
    }, 'fix': {}},
    'draw-18': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN275',
        'sub_763150#1.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-19': {'seed': 9, 'set': {
        'GetAbility#3.ret.0x0': 262144,
        'chitin.m_pObjectGame.m_innateSpells.m_pList.name': b'SPIN276',
        'sub_763150#1.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
