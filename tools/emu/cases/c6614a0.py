"""0x6614A0 CScreenSinglePlayer::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 29 of the 40
basic blocks of the original.
No set reaches the assertions at 0x6614E1, 0x66150B, 0x661541, 0x6615B5. No set
reaches 0x6615F6 (CScreenSinglePlayer::UpdatePartySelectionPanel), 0x6615FD.
"""
import world

CASE = world.case(0x6614A0, 382, 'CScreenSinglePlayer', 'CScreenSinglePlayer::SummonPopup')

SETS = {
    'draw-0': {'seed': 33, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x7).m_nID': 3}},
    'draw-5': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'SetActive#0.ret': 11, 'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
