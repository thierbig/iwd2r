"""0x66B6F0 CScreenSpellbook::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 56
basic blocks of the original.
No set reaches the assertions at 0x66B727, 0x66B799, 0x66B7F6, 0x66B845,
0x66B87B, 0x66B8A4, 0x66B8DF, 0x66B906. No set reaches 0x66B791, 0x66B7B1
(CUIManager::GetPanel), 0x66B7BC (CUIPanel::SetActive), 0x66B7C7
(CUIPanel::SetInactiveRender), 0x66B7D0 (CUIPanel::InvalidateRect), 0x66B7D9
(CBaldurEngine::PlayGUISound), 0x66B7E5 (CUIManager::GetPanel), 0x66B7F0,
0x66B80E (CUIPanel::SetEnabled), 0x66B817, 0x66B827, 0x66B836
(CUIManager::GetPanel), 0x66B83F, 0x66B85D (CUIPanel::GetControl) and 12
further blocks.
"""
import world

CASE = world.case(0x66B6F0, 563, 'CScreenSpellbook', 'CScreenSpellbook::DismissPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
