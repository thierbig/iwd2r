"""0x6614A0 CScreenSinglePlayer::SummonPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 40
basic blocks of the original.
No set reaches the assertions at 0x6614E1, 0x66150B, 0x661541, 0x6615B5. No set
reaches 0x6615F6 (CScreenSinglePlayer::UpdatePartySelectionPanel), 0x6615FD.
"""
import world

CASE = world.case(0x6614A0, 382, 'CScreenSinglePlayer', 'CScreenSinglePlayer::SummonPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2, 'set': {'this.m_cUIManager.m_pFocusedControl': 0, 'arg0': 3}},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 2, 'set': {
        'SetInactiveRender#0.ret': 2,
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this+0x30.GetPanel(0x0).m_nID': 1,
        'arg0': 3,
        'EnableMainPanel#0.ret': 5,
        'this.m_lPopupStack.count': 2,
    }},
    'draw-4': {'seed': 72, 'set': {
        'SetInactiveRender#0.ret': 2,
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this+0x30.GetPanel(0x0).m_nID': 1,
        'arg0': 3,
        'EnableMainPanel#0.ret': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
