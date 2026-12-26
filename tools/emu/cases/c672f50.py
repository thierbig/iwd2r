"""0x672F50 CScreenStore::SummonPopup, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 44 of the 53
basic blocks of the original. Not reached: 672fa6/672fd0/673006/67303b/67308c/
6730e9 are the dead `add esp,0x10` tails after `call 0x780c00` (the assert
ends the run); 672f91 needs a null list-node value (nodes are always placed);
672fbb and 6730d4 need GetPanel to answer null only at a later use of the
same panel id (it is a pure lookup: same question, same answer).
"""
import world

CASE = world.case(0x672F50, 503, 'CScreenStore', 'CScreenStore::SummonPopup')

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 12}, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'arg0': 11}, 'fix': {}},
    'draw-2': {'seed': 24, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 14}, 'fix': {}},
    'draw-5': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 1,
        'arg0': 12,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 1,
        'arg0': 12,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 0,
        'arg0': 12,
        'this+0x30.GetPanel(0xc)': 0,
    }},
    'draw-8': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 0,
        'arg0': 12,
        'this+0x30.GetPanel(0xc).m_nID': 5,
        'this+0x30.GetPanel(0x5)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
