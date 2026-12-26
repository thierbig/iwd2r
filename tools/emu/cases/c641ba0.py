"""0x641BA0 CScreenMap::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 35
basic blocks of the original.
No set reaches the assertions at 0x641BD7, 0x641C49, 0x641CA6, 0x641CD7. No set
reaches 0x641C41, 0x641C61 (CUIManager::GetPanel), 0x641C6C
(CUIPanel::SetActive), 0x641C77 (CUIPanel::SetInactiveRender), 0x641C80
(CUIPanel::InvalidateRect), 0x641C89 (CBaldurEngine::PlayGUISound), 0x641C95
(CUIManager::GetPanel), 0x641CA0, 0x641CBE (CUIPanel::SetEnabled), 0x641CC7
(CUIManager::GetPanel), 0x641CD2, 0x641CEF.
"""
import world

CASE = world.case(0x641BA0, 339, 'CScreenMap', 'CScreenMap::DismissPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
