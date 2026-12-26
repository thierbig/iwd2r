"""0x607380 CScreenCreateChar::OnKeyDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 33 of the 54
basic blocks of the original.
No set reaches 0x6073F6, 0x607496, 0x6074A1, 0x6074A5, 0x6074A9, 0x6074AB,
0x6074B0, 0x6074BD, 0x6074BF, 0x6074C9, 0x6074D0, 0x6074D4, 0x6074D8, 0x6074DA
and 7 further blocks.
"""
import world

CASE = world.case(0x607380, 451, 'CScreenCreateChar', 'CScreenCreateChar::OnKeyDown')

SETS = {
    'draw-0': {'seed': 16, 'set': {'this.m_lPopupStack.n2.data.m_nID': 11, 'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 625, 'set': {'this.m_lPopupStack.n2.data.m_nID': 12, 'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 12, 'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 12, 'this.m_lPopupStack.count': 0}},
    'draw-4': {'seed': 653, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n2.data.m_nID': 11}},
    'draw-5': {'seed': 39, 'set': {'this.m_lPopupStack.n2.data.m_nID': 12, 'this.m_lPopupStack.count': 1}},
    'draw-6': {'seed': 24, 'set': {'this.m_lPopupStack.n2.data.m_nID': 12, 'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
