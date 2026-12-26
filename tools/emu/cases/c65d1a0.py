"""0x65D1A0 CScreenSave::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 46
basic blocks of the original.
No set reaches the assertions at 0x65D1D8, 0x65D24A, 0x65D2A7, 0x65D2D7,
0x65D304, 0x65D32B. No set reaches 0x65D243, 0x65D262 (CUIManager::GetPanel),
0x65D26D (CUIPanel::SetActive), 0x65D278 (CUIPanel::SetInactiveRender),
0x65D281 (CUIPanel::InvalidateRect), 0x65D28A (CBaldurEngine::PlayGUISound),
0x65D296 (CUIManager::GetPanel), 0x65D2A1, 0x65D2BF (CUIPanel::SetEnabled),
0x65D2C8, 0x65D2D0, 0x65D2D2, 0x65D2ED, 0x65D2F5 (CUIManager::GetPanel) and 6
further blocks.
"""
import world

CASE = world.case(0x65D1A0, 439, 'CScreenSave', 'CScreenSave::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
