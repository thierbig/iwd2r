"""0x5E1DF0 CScreenCharacter::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 34
basic blocks of the original.
No set reaches the assertions at 0x5E1E2E, 0x5E1EAF, 0x5E1F0E. No set reaches
0x5E1E0E, 0x5E1E9C, 0x5E1EA8, 0x5E1EC7 (CUIManager::GetPanel), 0x5E1ED3
(CUIPanel::SetActive), 0x5E1EDE (CUIPanel::SetInactiveRender), 0x5E1EE7
(CUIPanel::InvalidateRect), 0x5E1EF0 (CBaldurEngine::PlayGUISound), 0x5E1EFC
(CUIManager::GetPanel), 0x5E1F07, 0x5E1F26 (CUIPanel::SetEnabled), 0x5E1F2F
(CScreenCharacter::UpdatePopupPanel), 0x5E1F3F.
"""
import world

CASE = world.case(0x5E1DF0, 341, 'CScreenCharacter', 'CScreenCharacter::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
