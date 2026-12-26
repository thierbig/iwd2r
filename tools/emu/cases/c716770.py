"""0x716770 CGameSprite::sub_716770, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 97 of the 143
basic blocks of the original.
"""
import world

CASE = world.case(0x716770, 1797, 'CGameSprite', 'CGameSprite::sub_716770', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 1345,
        'GetMaxSpellLevel#0.ret': 26,
        'arg0.m_abilityId.field_1D': 2,
        'Find#0.ret': 1,
        'this.m_spells[0].m_spellsByClass.m_lists[1].m_List.count': 2,
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'IsEvil#0.ret': 1,
        'GetMaxSpellLevel#0.ret': 2,
    }},
    'draw-2': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
        'Demand#0.ret': 1,
        'GetCasterLevel#0.ret': 1346,
        'GetAbilityCount#0.ret': 2,
    }},
    'draw-3': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
    }},
    'draw-4': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
        'GetMaxSpellLevel#0.ret': 26,
        'arg0.m_abilityId.field_1D': 2,
        'Find#0.ret': 1,
    }},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 0, 'set': {'arg0.m_abilityId.m_nClass': 3, 'arg0.m_abilityId.field_1E': 27}},
    'draw-7': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
        'GetMaxSpellLevel#0.ret': 26,
        'arg0.m_abilityId.field_1D': 2,
    }},
    'draw-8': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'new#0.0x4': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
    }},
    'draw-9': {'seed': 0, 'set': {
        'arg0.m_abilityId.m_nClass': 3,
        'new#0.0x4': 3,
        'chitin.m_pObjectGame.m_ruleTables.m_tSpontaneousCasting.m_nSizeY': 2,
        'GetClassLevel#0.ret': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
