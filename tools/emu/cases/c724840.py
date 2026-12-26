"""0x724840 CGameSprite::GetNumSpells, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x724840, 178, 'CGameSprite', 'CGameSprite::GetNumSpells', clean=True)

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_spells[0].m_spellsByClass.m_nHighestLevel': 0,
        'this.m_spells[1].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_spells[2].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 5,
        'this.m_spells[4].m_spellsByClass.m_nHighestLevel': 1,
        'this.m_spells[5].m_spellsByClass.m_nHighestLevel': 5,
        'this.m_spells[6].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 2,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_spells[0].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_spells[1].m_spellsByClass.m_nHighestLevel': 0,
        'this.m_spells[2].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 1,
        'this.m_spells[4].m_spellsByClass.m_nHighestLevel': 1,
        'this.m_spells[5].m_spellsByClass.m_nHighestLevel': 1,
        'this.m_spells[6].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_domainSpells.m_nHighestLevel': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_spells[0].m_spellsByClass.m_nHighestLevel': 0,
        'this.m_spells[1].m_spellsByClass.m_nHighestLevel': 5,
        'this.m_spells[2].m_spellsByClass.m_nHighestLevel': 0,
        'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 5,
        'this.m_spells[4].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_spells[5].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_spells[6].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 2,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_spells[0].m_spellsByClass.m_nHighestLevel': 5,
        'this.m_spells[1].m_spellsByClass.m_nHighestLevel': 0,
        'this.m_spells[2].m_spellsByClass.m_nHighestLevel': 1,
        'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_spells[4].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_spells[5].m_spellsByClass.m_nHighestLevel': 2,
        'this.m_spells[6].m_spellsByClass.m_nHighestLevel': 9,
        'this.m_domainSpells.m_nHighestLevel': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
