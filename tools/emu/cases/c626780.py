"""0x626780 CScreenInventory::UpdateContainerStatus, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 28 of the 31
basic blocks of the original.
No set reaches the assertion at 0x62680C. No set reaches 0x62683B.
"""
import world

CASE = world.case(0x626780, 247, 'CScreenInventory', 'CScreenInventory::UpdateContainerStatus')

SETS = {
    'draw-0': {'seed': 25, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-2': {'seed': 12, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 4}},
    'draw-4': {'seed': 15, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5}},
    'draw-5': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-6': {'seed': 3, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
