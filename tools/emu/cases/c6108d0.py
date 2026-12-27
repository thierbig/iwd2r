"""0x6108D0 CScreenCreateChar::OnPortraitLargeItemSelect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 30
basic blocks of the original (deny-retry enters the GetDeny do/while
retry head 0x6108DB as a jump target).
Unreached: 0x610951/0x61097A/0x6109A1 are dead `add esp,0x10` tails
behind the noreturn UtilAssert 0x780C00 calls for the m_pPortraits,
GetPanel(18) and GetControl(2) asserts (ours 6064/6068/6070); the
assert bodies (0x610965 and 0x61098C are the GetPanel/GetControl
NULL-assert push blocks) -- those callees
(0x4D4000/0x4D2CA0) run real code on the planted manager and never
return NULL here; 0x6109F8 is the GetTopPopup()-NULL ternary at the
UpdatePopupPanel tail (exe tests the popup head at [edi+0x53e]), and
an empty-stack pin (m_lPopupStack.count=0) yields NULL verdicts
without clearing that head.
"""
import world

CASE = world.case(0x6108D0, 355, 'CScreenCreateChar', 'CScreenCreateChar::OnPortraitLargeItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
    # GetDeny returns DENIED then SUCCESS: the do/while retry head
    # 0x6108DB is entered as a jump target (je 0x6108db; values
    # src/CGameObjectArray.cpp:26,29).
    'deny-retry': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'GetDeny#0.ret': 5,
        'GetDeny#1.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
