"""0x637170 CScreenJournal::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 45
basic blocks of the original.
No set reaches the assertions at 0x6371A7, 0x6371D3, 0x637235, 0x63725E,
0x6372AE, 0x6372E1, 0x637313. No set reaches 0x63722D, 0x63724D
(CUIManager::GetPanel), 0x637258, 0x637276 (CUIPanel::SetActive), 0x63727F
(CUIPanel::SetInactiveRender), 0x637288 (CUIPanel::InvalidateRect), 0x637291
(CBaldurEngine::PlayGUISound), 0x63729D (CUIManager::GetPanel), 0x6372A8,
0x6372C6 (CUIPanel::SetEnabled), 0x6372CF (CUIManager::GetPanel), 0x6372DA,
0x6372F9, 0x637304 and 1 further blocks.
"""
import world

CASE = world.case(0x637170, 448, 'CScreenJournal', 'CScreenJournal::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
