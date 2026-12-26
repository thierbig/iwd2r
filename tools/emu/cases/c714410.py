"""0x714410 CGameSprite::InitQuickSpellData, in a made-up world (tools/emu/world.py).

21 sets, found by the search in that module; they reach 132 of the 189
basic blocks of the original.
"""
import world

CASE = world.case(0x714410, 2446, 'CGameSprite', 'CGameSprite::InitQuickSpellData', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CInfGame::GetSpellcasterIndex', 'CGameSpriteSpellList::Find', 'CGameSpriteSpellList::Get', 'CGameSpriteGroupedSpellList::Find', 'CGameSpriteGroupedSpellList::Get'), clean=True)

SETS = {
    'draw-0': {'seed': 23, 'set': {'arg3': 3}},
    'draw-1': {'seed': 970, 'set': {'arg3': 7, 'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1}},
    'draw-2': {'seed': 5, 'set': {'arg1': 2, 'Find#1.out1': 0}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0, 'set': {'arg1': 3}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 23, 'set': {'arg1': 2}},
    'draw-7': {'seed': 5, 'set': {'arg1': 3}},
    'draw-8': {'seed': 1},
    'draw-9': {'seed': 22, 'set': {'arg1': 2}},
    'draw-10': {'seed': 23, 'set': {'arg3': 2, 'CanCast#0.ret': 0}},
    'draw-11': {'seed': 5, 'set': {
        'arg3': 7,
        'arg1': 1,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 19075,
    }},
    'draw-12': {'seed': 23, 'set': {'arg3': 3}},
    'draw-13': {'seed': 4},
    'draw-14': {'seed': 5},
    'draw-15': {'seed': 22},
    'draw-16': {'seed': 22, 'set': {'arg1': 3}},
    'draw-17': {'seed': 23, 'set': {'arg3': 3, 'this.m_domainSpells.m_lists[6].m_List.count': 0}},
    'draw-18': {'seed': 23, 'set': {'arg3': 3, 'this.m_domainSpells.m_lists[6].m_List.items[1].field_8': 3}},
    'draw-19': {'seed': 23, 'set': {
        'arg3': 3,
        'GetCasterLevel#0.ret': 3,
        'CancelRequest#0.ret': 2,
        'GetAbilityCount#1.ret': 5,
    }},
    'draw-20': {'seed': 23, 'set': {'arg3': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
