"""0x714F70 CGameSprite::GetSpellQuickButtons, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 109 of the 126
basic blocks of the original.
"""
import world

CASE = world.case(0x714F70, 1611, 'CGameSprite', 'CGameSprite::GetSpellQuickButtons', real=('CAbilityId::CAbilityId',), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'GetCasterType#0.ret': 4,
    }, 'fix': {}},
    'draw-1': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'chitin.m_pObjectGame.GetSpellcasterIndex(0x1)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
    'draw-2': {'seed': 437, 'set': {'chitin.m_pObjectGame.m_spells.m_pList.name': b'SPWI110'}, 'fix': {}},
    'draw-3': {'seed': 459, 'set': {'GetCasterLevel#0.ret': 2}, 'fix': {}},
    'draw-4': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'CanCast#0.ret': 0,
    }, 'fix': {}},
    'draw-5': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'this.m_bAllowEffectListCall': 0,
        'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items[0].field_8': 4294967295,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'fix': {}},
    'draw-7': {'seed': 1, 'fix': {}},
    'draw-8': {'seed': 10, 'set': {'this.m_spells.m_spellsByClass[0].m_lists[0].field_18': 27}, 'fix': {}},
    'draw-9': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'GetCasterType#0.ret': 2,
    }, 'fix': {}},
    'draw-10': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'chitin.m_pObjectGame.GetSpellcasterIndex(0x1)': 0,
        'Demand#2.ret': 0,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 6,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
    'draw-11': {'seed': 4, 'set': {
        'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.count': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
