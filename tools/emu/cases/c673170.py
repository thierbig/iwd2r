"""0x673170 CScreenStore::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 38
basic blocks of the original.
No set reaches the assertions at 0x6731A8, 0x673215, 0x673272. No set reaches
0x67320E, 0x67322D (CUIManager::GetPanel), 0x673238 (CUIPanel::SetActive),
0x673243 (CUIPanel::SetInactiveRender), 0x67324C (CUIPanel::InvalidateRect),
0x673255 (CBaldurEngine::PlayGUISound), 0x673261 (CUIManager::GetPanel),
0x67326C, 0x67328A (CUIPanel::SetEnabled), 0x673293, 0x67329B, 0x6732A0
(CScreenStore::UpdateRequesterPanel), 0x6732A7, 0x6732AC (CUIManager::GetPanel)
and 4 further blocks.
"""
import world

CASE = world.case(0x673170, 369, 'CScreenStore', 'CScreenStore::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
