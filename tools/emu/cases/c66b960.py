"""0x66B960 CScreenSpellbook::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 37
basic blocks of the original.
"""
import world

CASE = world.case(0x66B960, 401, 'CScreenSpellbook', 'CScreenSpellbook::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 1, 'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
