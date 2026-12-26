"""0x7500F0 CGameSprite::Rest, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 130 of the 196
basic blocks of the original.
"""
import world

CASE = world.case(0x7500F0, 3248, 'CGameSprite', 'CGameSprite::Rest', real=('CGameObject::GetPos',))

SETS = {
    'draw-0': {'seed': 12, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 1,
    }},
    'draw-1': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 0,
    }},
    'draw-2': {'seed': 20, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 9,
    }},
    'draw-3': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 0,
        'this.m_domainSpells.m_nHighestLevel': 1,
    }},
    'draw-4': {'seed': 2, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 9,
    }},
    'draw-5': {'seed': 14, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 0,
        'this.m_domainSpells.m_nHighestLevel': 1,
    }},
    'draw-6': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 0,
        'GetAbilityCount#20.ret': 2,
        'this.m_spells.m_spellsByClass[1].m_lists[1].m_List.items.0x4': 6,
    }},
    'draw-7': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 0,
        'GetAbility#44.ret.0x26': 0,
        'GetAbilityCount#89.ret': 3,
        'Release#24.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
