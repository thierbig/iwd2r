"""0x714410 CGameSprite::InitQuickSpellData, in a made-up world (tools/emu/world.py).

20 sets, found by the search in that module; they reach 131 of the 189
basic blocks of the original.
"""
import world

CASE = world.case(0x714410, 2446, 'CGameSprite', 'CGameSprite::InitQuickSpellData', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CInfGame::GetSpellcasterIndex', 'CGameSpriteSpellList::Find', 'CGameSpriteSpellList::Get', 'CGameSpriteGroupedSpellList::Find', 'CGameSpriteGroupedSpellList::Get'), clean=True)

SETS = {
    'draw-0': {'seed': 23, 'set': {
        'arg3': 3,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_domainSpells.m_nHighestLevel': 'void*', 'this.m_domainSpells.m_lists[6].m_List.items.0x10': 'void*'}},
    'draw-1': {'seed': 970, 'set': {
        'arg3': 7,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
    }, 'fix': {}},
    'draw-2': {'seed': 5, 'set': {'arg1': 2, 'Find#1.out1': 0}, 'fix': {}},
    'draw-3': {'seed': 3, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {'arg1': 3}, 'fix': {}},
    'draw-5': {'seed': 2, 'fix': {}},
    'draw-6': {'seed': 23, 'set': {'arg1': 2}, 'fix': {}},
    'draw-7': {'seed': 5, 'set': {'arg1': 3}, 'fix': {}},
    'draw-8': {'seed': 1, 'fix': {}},
    'draw-9': {'seed': 22, 'set': {'arg1': 2}, 'fix': {}},
    'draw-10': {'seed': 23, 'set': {'arg3': 2, 'CanCast#0.ret': 0}, 'fix': {}},
    'draw-11': {'seed': 5, 'set': {
        'arg3': 7,
        'arg1': 1,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 19075,
    }, 'fix': {}},
    'draw-12': {'seed': 4, 'fix': {}},
    'draw-13': {'seed': 5, 'fix': {}},
    'draw-14': {'seed': 22, 'fix': {}},
    'draw-15': {'seed': 23, 'set': {'arg3': 3}, 'fix': {}},
    'draw-16': {'seed': 22, 'set': {'arg1': 3}, 'fix': {}},
    'draw-17': {'seed': 23, 'set': {
        'arg3': 3,
        'this.m_domainSpells.m_lists[6].m_List.count': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_domainSpells.m_nHighestLevel': 'void*', 'this.m_domainSpells.m_lists[6].m_List.items.0x10': 'void*'}},
    'draw-18': {'seed': 23, 'set': {
        'arg3': 3,
        'GetCasterLevel#0.ret': 3,
        'CancelRequest#0.ret': 2,
        'GetAbilityCount#1.ret': 5,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-19': {'seed': 23, 'set': {
        'arg3': 2,
        'CanCast#0.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
