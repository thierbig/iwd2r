"""0x661640 CScreenSinglePlayer::DismissPopup, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 20 of the 56
basic blocks of the original.
No set reaches the assertions at 0x661666, 0x6616B1, 0x661700, 0x661772,
0x6617CF, 0x661819. No set reaches 0x661657 (CUIManager::GetPanel), 0x661660,
0x66168B, 0x66169A, 0x66169E, 0x6616D5, 0x6616DB, 0x6616E0, 0x66176A, 0x66178A
(CUIManager::GetPanel), 0x661795 (CUIPanel::SetActive), 0x6617A0
(CUIPanel::SetInactiveRender), 0x6617A9 (CUIPanel::InvalidateRect), 0x6617B2
(CBaldurEngine::PlayGUISound) and 10 further blocks.
"""
import world

CASE = world.case(0x661640, 502, 'CScreenSinglePlayer', 'CScreenSinglePlayer::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
