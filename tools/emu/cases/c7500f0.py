"""0x7500F0 CGameSprite::Rest, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 130 of the 196
basic blocks of the original.
"""
import world

CASE = world.case(0x7500F0, 3248, 'CGameSprite', 'CGameSprite::Rest', real=('CGameObject::GetPos', 'CGameObject::GetPos', 'CGameObject::GetPos', 'CGameObject::GetPos'), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 906, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
    }},
    'draw-1': {'seed': 21, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 1,
    }},
    'draw-2': {'seed': 271, 'set': {
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
        'this.m_domainSpells.m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
    }},
    'draw-3': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 1,
    }},
    'draw-4': {'seed': 3, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 9,
    }},
    'draw-5': {'seed': 906, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 1,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 9,
    }},
    'draw-6': {'seed': 450, 'set': {
        'chitin.m_pObjectGame.m_spells.m_nCount': 1073741824,
        'chitin.m_pObjectGame.m_innateSpells.m_nCount': 1073741824,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 2,
        'this.m_spells.m_spellsByClass[1].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[5].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[6].m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[2].m_nHighestLevel': 9,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 0,
        'this.m_spells.m_spellsByClass[4].m_nHighestLevel': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
