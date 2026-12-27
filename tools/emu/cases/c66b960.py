"""0x66B960 CScreenSpellbook::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 28 of the 37
basic blocks of the original. the 9 missed blocks are dead: add-esp after the noreturn UtilAssert 0x780C00 calls or arms behind redundant re-tests of values already known nonzero (0x66B994 0x66BABB 0x66BAA0 0x66BA58)
"""
import world

CASE = world.case(0x66B960, 401, 'CScreenSpellbook', 'CScreenSpellbook::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}, 'fix': {}},
    'draw-1': {'seed': 1, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 3, 'fix': {}},
    'draw-4': {'seed': 20, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.count': 1,
        'chitin.m_pObjectGame': 0,
    }, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 0, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
