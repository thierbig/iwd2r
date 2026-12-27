"""0x654CB0 CScreenOptions::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets: the 4 original search sets plus 2 steered ones; they reach 30 of
the 38 basic blocks, all EQUAL (assert-terminated EQUALs included).

Steered: assert-1184 pins the tail node's data to NULL so RemoveTail's
inlined GetTail yields NULL (assert 0x654CE7, exe line 1184); assert-1325
pins the PURE lookup this+0x30.GetPanel(0x7)=0 for the removed tail's id
(assert 0x654D13, exe line 1325). Unreachable here: 0x654cfc/0x654d28/
0x654d8a/0x654db3/0x654e03 are the add-esp,0x10 tails behind noreturn
UtilAssert 0x780C00; 0x654d75 needs the second GetTail to return NULL,
but the RemoveAt helper 0x7fb3e3 is an unmodeled stub, so both reads load
the same planted node; 0x654d9e and 0x654dee re-ask GetPanel with the
same id an earlier lookup already answered, so the pure tag returns the
same non-null answer.
"""
import world

CASE = world.case(0x654CB0, 369, 'CScreenOptions', 'CScreenOptions::DismissPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'this.m_lPopupStack.n1.data.m_nID': 8,
        'this.m_lPopupStack.n2.data.m_nID': 9,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 9,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
    'assert-1184': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data': 0}, 'fix': {}},
    'assert-1325': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 7,
                                       'this+0x30.GetPanel(0x7)': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
