"""0x67FAA0 CUIControlScrollBarStoreBuyDrinksDrink::OnScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 16
basic blocks of the original.
engine-null / pgame-null / clamp-assert steer the engine-NULL, game-NULL and out-of-range paths.
"""
import world

CASE = world.case(0x67FAA0, 252, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 20,
        'chitin.m_pEngineStore.m_nTopDrinkItem': 5,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_142': 10,
        'this.field_144': 0,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 9,
        'chitin.m_pEngineStore.m_nTopDrinkItem': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_142': 5,
        'this.field_144': 0,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 1,
        'chitin.m_pEngineStore.m_nTopDrinkItem': 1,
    }},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineStore': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_nTopDrinkItem': 5,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 20,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'this.field_142': 5,
        'this.field_144': 3,
        'chitin.m_pEngineStore.m_nTopDrinkItem': -1,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
