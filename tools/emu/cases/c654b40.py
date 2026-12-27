"""0x654B40 CScreenOptions::SummonPopup, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 29 of the 36
basic blocks of the original.  The three reachable assertion arms are
covered: 0x654B81 (assert 0x46d, a stack node whose panel is NULL),
0x654BAB (assert 0x55a on the stack panel's own id -- the node's
CUIPanel draws m_nID 0x3 while the argument draws 0x7, so this GetPanel
question differs from the tail lookup) and 0x654BE1 (assert 0x473 on
the argument id, with an empty stack).
The other seven blocks cannot be reached: 0x654B96, 0x654BC0, 0x654BF6,
0x654C36 and 0x654C86 are the add esp,0x10 behind the noreturn
UtilAssert calls, and 0x654C21 / 0x654C71 (asserts 0x52d and 0x55a
again) re-ask GetPanel(ebx+0x20) -- the same question the first lookup
at 0x654BA0 already asked and had answered nonzero, and GetPanel is
PURE here: same question, same answer within a run.
"""
import world

CASE = world.case(0x654B40, 358, 'CScreenOptions', 'CScreenOptions::SummonPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 6, 'set': {'this.m_lPopupStack.count': 1}},
    'assert-46d': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data': 0}},
    'assert-55a': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x3)': 0}},
    'assert-473': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this+0x30.GetPanel(0x7)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
