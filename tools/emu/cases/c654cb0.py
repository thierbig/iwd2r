"""0x654CB0 CScreenOptions::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 38
basic blocks of the original.
No set reaches the assertions at 0x654CE7, 0x654D13, 0x654D75, 0x654D9E,
0x654DEE. No set reaches 0x654D6D, 0x654D8D (CUIManager::GetPanel), 0x654D98,
0x654DB6 (CUIPanel::SetActive), 0x654DBF (CUIPanel::SetInactiveRender),
0x654DC8 (CUIPanel::InvalidateRect), 0x654DD1 (CBaldurEngine::PlayGUISound),
0x654DDD (CUIManager::GetPanel), 0x654DE8, 0x654E06 (CUIPanel::SetEnabled),
0x654E0F (CScreenOptions::UpdatePopupPanel), 0x654E1C.
"""
import world

CASE = world.case(0x654CB0, 369, 'CScreenOptions', 'CScreenOptions::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
