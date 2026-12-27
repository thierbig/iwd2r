"""0x641990 CScreenMap::SummonPopup, in a made-up world (tools/emu/world.py).

12 sets; they reach 38 of the 47 basic blocks of the original.
The draw-* sets were found by the search in that module; the rest are
hand-steered against the pure CUIManager::GetPanel question tags:
tail-3/tail-4/tail-50 point the tags at the planted tail panel so the
whole popup path runs (ResetPopupPanel switch arm 0x641d00 for id 3,
arm 0x641f10 for id 4, default assert 0x540 for 0x50); tail-none-1450
plants a tail node whose data is NULL so the GetTail assert at
0x6419D1 (line 1450) fires; enable1-null-1301 and main-null-1456 fire
the asserts at 0x6419FB and 0x641A31 by giving the tags NULL answers.

The 9 blocks still missed: 0x641A10/0x641A46/0x641A7B/0x641AC2/
0x641B1F/0x641B53 are the continuations after the NORETURN UtilAssert
calls; 0x641B0A/0x641B3E are the EnablePopupPanel(2)/UpdatePopupPanel
NULL asserts, but ResetPopupPanel asks the identical GetPanel question
one branch earlier (0x641A55 reloads [ebx+0x20], ebx being the same
GetPanel result), so its assert at 0x641A66 fires first whenever the
answer is NULL; 0x641A66 itself needs the tail's id tag answered
non-NULL while the same GetPanel answer for the ResetPopupPanel panel
is NULL -- with the one planted panel object the two questions always
share an answer, and no kept seed draw splits them.
"""
import world

CASE = world.case(0x641990, 457, 'CScreenMap', 'CScreenMap::SummonPopup')

SETS = {
    'draw-0': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 8, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 5}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'SetEnabled#1.ret': 3}},
    'draw-5': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'InvalidateRect#0.ret': 2}},
    'tail-3': {'seed': 0, 'set': {
        'arg0': 3,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': '&this.m_lPopupStack.n0.data',
    }},
    'tail-4': {'seed': 0, 'set': {
        'arg0': 4,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x4)': '&this.m_lPopupStack.n0.data',
    }},
    'tail-50': {'seed': 0, 'set': {
        'arg0': 0x50,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 0x50,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x50)': '&this.m_lPopupStack.n0.data',
    }},
    'tail-none-1450': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
        'chitin.m_pObjectGame': 'CInfGame*',
    }},
    'enable1-null-1301': {'seed': 0, 'set': {
        'arg0': 3,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': 0,
    }},
    'main-null-1456': {'seed': 0, 'set': {
        'arg0': 4,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': '&this.m_lPopupStack.n0.data',
        'this+0x30.GetPanel(0x4)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
