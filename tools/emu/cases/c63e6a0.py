"""0x63E6A0 CScreenLoad::CancelEngine, in a made-up world (tools/emu/world.py).

7 sets; they reach all 6 basic blocks of the original (2 when the row list
was made). Three plain sets from the search, with nothing on the popup
stack. Four are written by hand:
- 'null-panel': the last node is there but holds no panel; the loop ends
  before its first round.
- 'one-popup', 'two-popups', 'three-popups': CScreenLoad::OnCancelButtonClick
  and CScreenLoad::DismissPopup run for real (CASE['real']), so every round
  takes the last panel off the stack and the loop ends by itself. The loop
  runs one, two and three times; the second round dismisses the panel that
  was below the first, and the last round leaves the stack empty.  The ids
are 1 and 2: ShowPopupPanel asserts (line 1896) for any other panel.

Not tested: what OnCancelButtonClick and DismissPopup call is stubbed
(ShowPopupPanel, CUIManager::GetPanel, CUIPanel::SetActive, EnableMainPanel,
UpdateMainPanel: their own cases, and the row of 0x63DDF0 DismissPopup).
The lock is stubbed on our side (CCriticalSection::Lock and Unlock).

A stub in place of DismissPopup never empties the stack: the loop then
never ends, which is why the search could not find these sets.
"""
import world

CASE = world.case(0x63E6A0, 31, 'CScreenLoad', 'CScreenLoad::CancelEngine',
                  real=('CScreenLoad::OnCancelButtonClick', 'CScreenLoad::DismissPopup'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'null-panel': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data': 0}},
    'one-popup': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'two-popups': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_lPopupStack.n1.data.m_nID': 2,
    }},
    'three-popups': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_lPopupStack.n1.data.m_nID': 2,
        'this.m_lPopupStack.n2.data.m_nID': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
