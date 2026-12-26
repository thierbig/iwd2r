"""0x627990 CScreenInventory::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 61
basic blocks of the original.
No set reaches the assertions at 0x6279C8, 0x6279F4, 0x627A58, 0x627A81,
0x627AD1, 0x627B0A, 0x627B7D, 0x627BB5. No set reaches 0x627A51, 0x627A70
(CUIManager::GetPanel), 0x627A7B, 0x627A99 (CUIPanel::SetActive), 0x627AA2
(CUIPanel::SetInactiveRender), 0x627AAB (CUIPanel::InvalidateRect), 0x627AB4
(CBaldurEngine::PlayGUISound), 0x627AC0 (CUIManager::GetPanel), 0x627ACB,
0x627AE9 (CUIPanel::SetEnabled), 0x627AF2
(CScreenInventory::CheckEnableButtons), 0x627AF9 (CUIManager::GetPanel),
0x627B04, 0x627B22 and 15 further blocks.
"""
import world

CASE = world.case(0x627990, 579, 'CScreenInventory', 'CScreenInventory::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
