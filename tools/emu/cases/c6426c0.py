"""0x6426C0 CScreenMap::CancelEngine, in a made-up world (tools/emu/world.py).

6 sets; they reach all 6 basic blocks of the original (2 when the row list
was made). Three plain sets from the search, with nothing on the popup
stack. Three are written by hand, with one, two and three panels on the
popup stack: CScreenMap::OnCancelButtonClick and CScreenMap::DismissPopup
run for real (CASE['real']), so every round takes the last panel off the
stack and the loop ends by itself. The loop runs one, two and three times;
the second round dismisses the panel that was below the first, and the
last round leaves the stack empty, so EnableMainPanel(TRUE) and
UpdateMainPanel run.

Not tested: what OnCancelButtonClick and DismissPopup call is stubbed
(ShowPopupPanel, CUIManager::GetPanel, CUIPanel::SetActive, EnableMainPanel,
UpdateMainPanel: their own cases, and the row of 0x641BA0 DismissPopup).
The lock is stubbed on our side (CCriticalSection::Lock and Unlock).

A stub in place of DismissPopup never empties the stack: the loop then
never ends, which is why the search could not find these sets.
"""
import world

CASE = world.case(0x6426C0, 31, 'CScreenMap', 'CScreenMap::CancelEngine',
                  real=('CScreenMap::OnCancelButtonClick', 'CScreenMap::DismissPopup'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'one-popup': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 6,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'two-popups': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'three-popups': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
