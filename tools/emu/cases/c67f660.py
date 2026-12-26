"""0x67F660 CUIControlScrollBarStoreBuyDrinksDrink::OnScrollUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 17
basic blocks of the original.
No set reaches the assertions at 0x67F674, 0x67F6F1, 0x67F719.
"""
import world

CASE = world.case(0x67F660, 243, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopDrinkItem': 5,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 7,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopDrinkItem': 5,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopDrinkItem': 5,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 9,
    }},
    'draw-3': {'seed': 5, 'set': {
        'chitin.m_pEngineStore.m_nTopDrinkItem': 1,
        'chitin.m_pEngineStore.m_pStore.m_nDrinks': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
