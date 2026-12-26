"""0x641990 CScreenMap::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 47
basic blocks of the original.
No set reaches the assertions at 0x6419D1, 0x6419FB, 0x641A31, 0x641A66,
0x641B0A, 0x641B3E.
"""
import world

CASE = world.case(0x641990, 457, 'CScreenMap', 'CScreenMap::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 4}},
    'draw-1': {'seed': 3, 'set': {'arg0': 5, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 2, 'set': {'arg0': 4}},
    'draw-3': {'seed': 0, 'set': {'arg0': 4, 'this+0x30.GetPanel(0x4).m_nID': 0}},
    'draw-4': {'seed': 1, 'set': {'arg0': 3}},
    'draw-5': {'seed': 3, 'set': {'arg0': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
