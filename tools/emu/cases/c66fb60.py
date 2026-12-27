"""
6 search sets plus 3 steered sets; they reach 34 of the 41 basic blocks
of the original, all EQUAL (assert-terminated EQUALs included).

Steered: the PURE lookup CUIManager::GetPanel answers by its tag, so
assert-1519 pins arg0=2 and this+0x30.GetPanel(0x2)=0 (assert 0x66FC01,
exe line 1519); assert-1355 sweeps GetPanel(0x0..0x5)=0 so the stack
tail panel's own id hits one (assert 0x66FBCB, exe line 1355);
assert-1382 pins the found panel's m_nID to 5 and GetPanel(0x5)=0
(assert 0x66FC38).
Unreachable here: 0x66fbb6/0x66fbe0/0x66fc16/0x66fc4d/0x66fcd1 are the
add-esp,0x10 tails behind noreturn UtilAssert 0x780C00; 0x66fba1 needs
a NULL GetTail value and planted list nodes never hold NULL; 0x66fcbc
re-asks GetPanel with the same id the earlier lookup answered, so the
pure tag returns the same non-null answer.
"""
import world

CASE = world.case(0x66FB60, 385, 'CScreenStart', 'CScreenStart::SummonPopup')

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'assert-1519': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 2, 'this+0x30.GetPanel(0x2)': 0}, 'fix': {}},
    'assert-1355': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x0)': 0, 'this+0x30.GetPanel(0x1)': 0, 'this+0x30.GetPanel(0x2)': 0, 'this+0x30.GetPanel(0x3)': 0, 'this+0x30.GetPanel(0x4)': 0, 'this+0x30.GetPanel(0x5)': 0}, 'fix': {}},
    'assert-1382': {'seed': 2, 'set': {'arg0': 2, 'this+0x30.GetPanel(0x2).m_nID': 5, 'this+0x30.GetPanel(0x5)': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
