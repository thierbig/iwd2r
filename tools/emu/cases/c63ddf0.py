"""0x63DDF0 CScreenLoad::DismissPopup, in a made-up world (tools/emu/world.py).

17 sets; they reach 30 of the 35 basic blocks of the original: the 7 the
search in that module found (draw-*, assert-2044, assert-1896) and 10
written by hand.  The popup stack is planted as an MFC list whose nodes
are named n0, n1, ... from the bottom: the tail node (n1 of two, n2 of
three) is the popup dismissed, the one below it becomes the top.
The hand-written sets bind: assert-2027 (a tail node whose data is NULL
stops at 0x63DE28); the no-tail arm with and without a captured control
(EnableMainPanel(1), UpdateMainPanel); the new top's id 1 and 2 against
the unsigned range test (id 0, 3 and -1 all end in assert 1896 at
0x63DF24, 1 and 2 return); a third popup (n2 dismissed, n1 becomes top).
Not tested:
0x63DEF7 (assert 1822): GetPanel is a lookup, so the same question gets
the same answer at 0x63DEB8 and at 0x63DEEC; a NULL answer at 0x63DEB8
makes the real 0x4D3980 store [0xF4] through the NULL panel (0x4D3986)
before the assert - the fixture stops the original there as 'NULL
receiver', and a non-NULL answer cannot reach the assert.
0x63DE3D/0x63DEAF/0x63DF0C/0x63DF3A: dead add esp,0x10 tails behind the
noreturn UtilAssert 0x780C00.
The callees are stubs: the popup list change is compared (the original's
in-image RemoveTail 0x7FB3E3 runs, ours' delete is stubbed), nothing of
CUIPanel, CUIManager or CBaldurEngine runs here.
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

    # hand-written.  The nodes are n0, n1, ... from the bottom of the stack: with
    # two popups n1 is dismissed and n0 becomes the top one (n2 and n1 for three).
    'assert-2027': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n1.data': 0}},
    'no-tail':{'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'no-tail-no-capture': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'tail-id1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n1.data.m_nID': 2, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'tail-id2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n1.data.m_nID': 1, 'this.m_lPopupStack.n0.data.m_nID': 2}},
    'assert-1896-id0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n0.data.m_nID': 0}},
    'assert-1896-id3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n0.data.m_nID': 3}},
    'assert-1896-negative': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n0.data.m_nID': -1}},
    'three-deep': {'seed': 1, 'set': {'this.m_lPopupStack.count': 3, 'this.m_lPopupStack.n2.data.m_nID': 2, 'this.m_lPopupStack.n1.data.m_nID': 1}},
    'three-deep-no-capture': {'seed': 1, 'set': {'this.m_lPopupStack.count': 3, 'this.m_cUIManager.m_pFocusedControl': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
