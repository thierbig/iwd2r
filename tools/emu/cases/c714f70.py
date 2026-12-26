"""0x714F70 CGameSprite::GetSpellQuickButtons, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 62 of the 126
basic blocks of the original.
"""
import world

CASE = world.case(0x714F70, 1611, 'CGameSprite', 'CGameSprite::GetSpellQuickButtons', clean=True)

SETS = {
    'draw-0': {'seed': 437},
    'draw-1': {'seed': 10, 'set': {'this.m_spells.m_spellsByClass[0].m_lists[0].field_18': 27}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 459},
    'draw-5': {'seed': 10, 'set': {
        'this.m_spells.m_spellsByClass[0].m_lists[4].m_List.count': 0,
        'this.m_spells.m_spellsByClass[0].m_lists[0].field_18': 15,
        'this.m_spells.m_spellsByClass[0].m_lists[2].field_18': 4,
    }},
    'draw-6': {'seed': 10, 'set': {
        'this.m_spells.m_spellsByClass[0].m_lists[0].field_18': 27,
        'this.m_spells.m_spellsByClass[0].m_lists[0].m_List.items.0x20': 1,
        'this.m_spells.m_spellsByClass[0].m_lists[0].m_List.items.0x1c': 2,
        'this.m_spells.m_spellsByClass[0].m_lists[4].m_List.count': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
