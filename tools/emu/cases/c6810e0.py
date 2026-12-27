"""0x6810E0 CUIControlScrollBarStoreSpell::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x6810E0, 240, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_nTopSpellItem': 5,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_lSpellItems.count': 9,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'this.field_144': 1,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'this.field_144': 1,
        'this.field_142': 10,
        'chitin.m_pEngineStore.m_nTopSpellItem': -1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
