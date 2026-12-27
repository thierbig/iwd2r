"""0x63DDF0 CScreenLoad::DismissPopup, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 35
basic blocks of the original.
assert-2044 (this.m_lPopupStack.n1.data = 0) fires the second node-data
assert 2044 at 0x63DE9A - the first test at 0x63DE28 reads the node
before the body's callees re-point/clear it, so it is not steerable.
assert-1896 (n1.data.m_nID = 7) drives the deep path (GetPanel(7),
SetActive(1), SetInactiveRender, InvalidateRect, PlayGUISound(GAM_03),
SetEnabled) into the m_nID > 2 assert 1896 at 0x63DF24.
Unreached: 0x63DE3D/0x63DEAF/0x63DF0C/0x63DF3A are dead add esp,0x10
tails behind the noreturn UtilAssert 0x780C00; 0x63DEF7 (assert 1822)
needs GetPanel(X) = 0, which would crash the real 0x4D3980 on a NULL
panel first; 0x63DE28 as above.
"""
import world

CASE = world.case(0x63DDF0, 338, 'CScreenLoad', 'CScreenLoad::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 9},
    'assert-2044': {'seed': 1, 'set': {'this.m_lPopupStack.n1.data': 0}},
    'assert-1896': {'seed': 1, 'set': {'this.m_lPopupStack.n1.data.m_nID': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
