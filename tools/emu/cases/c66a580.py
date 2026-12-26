"""0x66A580 CScreenSpellbook::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 39
basic blocks of the original.
No set reaches the assertions at 0x66A60E, 0x66A644, 0x66A66D, 0x66A6CB. No set
reaches 0x66A6A2, 0x66A6BC, 0x66A6C9.

Without the fix (0x66A6A6, an unknown popup) the set draw-1 differs.
"""
import world

CASE = world.case(0x66A580, 396, 'CScreenSpellbook', 'CScreenSpellbook::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 50,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
    'draw-3': {'seed': 9, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
    'draw-4': {'seed': 13, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
