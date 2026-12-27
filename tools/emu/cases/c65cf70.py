"""0x65CF70 CScreenSave::SummonPopup, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 46 of the 58
basic blocks of the original.
Missed, structural (not chased):
- 0x65CFC6/0x65CFF0/0x65D026/0x65D05D/0x65D090/0x65D0F7/0x65D156/0x65D17D
  are the dead `add esp,0x10` tails behind the noreturn assert 0x780C00;
- 0x65D112/0x65D128 (assert line 1995) sit behind dispatch #2, which
  re-tests the same popup id dispatch #1 already passed, so any bad id
  dies at the first assert (line 1957) instead;
- 0x65D0E2/0x65D141 re-ask a `this+0x30.GetPanel(<id>)` tag that had to
  return a panel earlier in the same run (0x65D03B), so a pin can not
  single out the later call for NULL.
"""
import world

CASE = world.case(0x65CF70, 550, 'CScreenSave', 'CScreenSave::SummonPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this+0x30.GetPanel(0x7).m_nID': 1,
    }},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-6': {'seed': 13, 'set': {'this.m_lPopupStack.count': 1}},
    'popup-tail-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
    }},
    'enablepanel-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x3)': 0,
    }},
    'getpanel-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x7)': 0,
    }},
    'resetpopup-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x7).m_nID': 1,
        'this+0x30.GetPanel(0x1)': 0,
    }},
    'showpopup-ctl-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x7).m_nID': 1,
        'this+0x30.GetPanel(0x1).GetControl(0x7)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
