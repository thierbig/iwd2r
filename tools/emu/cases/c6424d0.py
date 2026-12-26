"""0x6424D0 CScreenMap::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 30
basic blocks of the original.
No set reaches the assertions at 0x64259A, 0x6425C2. No set reaches 0x64250C,
0x642623.
"""
import world

CASE = world.case(0x6424D0, 346, 'CScreenMap', 'CScreenMap::OnDoneButtonClick', real=('CGameArea::GetAreaNotes', 'CGameArea::GetAreaNotes'))

SETS = {
    'draw-0': {'seed': 35, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 4}},
    'draw-2': {'seed': 35, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': 0,
    }},
    'draw-3': {'seed': 38, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-4': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
