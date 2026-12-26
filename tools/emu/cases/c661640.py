"""0x661640 CScreenSinglePlayer::DismissPopup, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 40 of the 56
basic blocks of the original.
No set reaches the assertions at 0x661666, 0x6616B1, 0x661700, 0x661772,
0x6617CF. No set reaches 0x661657 (CUIManager::GetPanel), 0x661660, 0x6616D5,
0x6616DB, 0x6616E0.
"""
import world

CASE = world.case(0x661640, 502, 'CScreenSinglePlayer', 'CScreenSinglePlayer::DismissPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 10,
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 7,
    }},
    'draw-2': {'seed': 7, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 8,
        'this.m_lPopupStack.n0.data.m_nID': 3,
    }},
    'draw-3': {'seed': 0, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 7,
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 8,
    }},
    'draw-5': {'seed': 37, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 8,
        'this.m_lPopupStack.n1.data.m_nID': 10,
    }},
    'draw-6': {'seed': 1, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'UpdatePartySelectionPanel#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
