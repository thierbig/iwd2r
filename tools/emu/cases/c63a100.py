"""0x63A100 CScreenKeymaps::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 39
basic blocks of the original.
No set reaches the assertions at 0x63A137, 0x63A19B, 0x63A1DB, 0x63A238,
0x63A260. No set reaches 0x63A1D3, 0x63A1F3 (CUIManager::GetPanel), 0x63A1FE
(CUIPanel::SetActive), 0x63A209 (CUIPanel::SetInactiveRender), 0x63A212
(CUIPanel::InvalidateRect), 0x63A21B (CBaldurEngine::PlayGUISound), 0x63A227
(CUIManager::GetPanel), 0x63A232, 0x63A250 (CUIPanel::SetEnabled), 0x63A259,
0x63A279.
"""
import world

CASE = world.case(0x63A100, 381, 'CScreenKeymaps', 'CScreenKeymaps::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
