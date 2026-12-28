"""0x67E840 CScreenStore::CancelEngine, in a made-up world (tools/emu/world.py).

5 sets. draw-0..3 are the original search finds; each drives one
OnCancelButtonClick round (draw-0 pops id 12, the rest run the empty
stack -> EnableMainPanel(TRUE) tail), so together they reach all 6
basic blocks of the original, including 0x67E84A (loop head), 0x67E862
(the jmp back after OnCancelButtonClick returns) and 0x67E864 (loop
exit). The loop head/exit pair needs a TWO-popup stack, which is what
draw-4 plants: m_lPopupStack ids [10, 11] over an 8-panel manager, so
round 1 pops id 11 and shows popup 10, round 2 pops popup 10 and runs
the empty-stack EnableMainPanel(TRUE) tail through
DismissPopup/OnCancelButtonClick (real callees).
draw-4 is the set that exposed the fixed EnableMainPanel bug: with a
non-empty main panel the exe's SetEnabled(m_pMainPanel, TRUE)
(0x672e7f -> 0x4d29d0) records SetActive/SetInactiveRender on the main
panel's controls plus its NormalizePanelRect; ours dropped the call
entirely (fixed in EnableMainPanel, see that commit).
"""
import world

CASE = world.case(0x67E840, 45, 'CScreenStore', 'CScreenStore::CancelEngine', real=('CScreenStore::OnCancelButtonClick', 'CScreenStore::DismissPopup'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 12,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 20,
    }},
    'draw-1': {'seed': 17, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 11,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 12,
    }},
    'draw-2': {'seed': 18, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 10,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 20,
    }},
    'draw-3': {'seed': 19, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 14,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 14,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_cUIManager.m_bInitialized': 1,
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_cUIManager.m_lPanels.count': 8,
        'this.m_cUIManager.m_lPanels.n0.data.m_nID': 10,
        'this.m_cUIManager.m_lPanels.n1.data.m_nID': 11,
        'this.m_cUIManager.m_lPanels.n2.data.m_nID': 0,
        'this.m_cUIManager.m_lPanels.n3.data.m_nID': 1,
        'this.m_cUIManager.m_lPanels.n4.data.m_nID': -5,
        'this.m_cUIManager.m_lPanels.n5.data.m_nID': -4,
        'this.m_cUIManager.m_lPanels.n6.data.m_nID': -3,
        'this.m_cUIManager.m_lPanels.n7.data.m_nID': -2,
        'this.m_pMainPanel.m_nID': 4,
        'this.m_pStore': 0,
        'this.m_pButtonBar.m_lControls.count': 4,
        'this.m_pButtonBar.m_lControls.n0.data.m_nID': 1,
        'this.m_pButtonBar.m_lControls.n1.data.m_nID': 2,
        'this.m_pButtonBar.m_lControls.n2.data.m_nID': 3,
        'this.m_pButtonBar.m_lControls.n3.data.m_nID': 4,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
