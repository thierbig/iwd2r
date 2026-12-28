"""0x654CB0 CScreenOptions::DismissPopup, in a made-up world (tools/emu/world.py).

7 sets: the 4 original search sets plus 3 hand-written ones; they reach 31 of
the 38 basic blocks, all EQUAL (assert-terminated EQUALs included).

The path, as both sides run it: KillCapture inlined (0x654CB4 reads
m_pCapturedControl, vcall slot 0xc 0x654CC4 = KillFocus, store NULL 0x654CC7);
GetTail 0x654CD4, RemoveTail 0x654CDE - the list runs for real on the
original's side (RemoveAt 0x7FB3E3 unlinks the node, FreeNode 0x7FBE35);
assert 1184 0x654CE7; ShowPopupPanel(id, FALSE): GetPanel 0x654D08, assert 1325
0x654D13, SetActive(0) 0x654D2F, SetInactiveRender(0) 0x654D38; GetPanel(2),
InvalidateRect(NULL) 0x654D4A; then GetTailPosition 0x654D4F: empty ->
EnableMainPanel(TRUE) 0x654D5D, UpdateMainPanel 0x654D64 (draw-1); not empty ->
GetTail 0x654D6E, assert 1201 0x654D75, ShowPopupPanel(id, TRUE) with
InvalidateRect and PlayGUISound 0x654DD8, then EnablePopupPanel: GetPanel,
assert 1370 0x654DEE, SetEnabled(TRUE) 0x654E0A, and UpdatePopupPanel(id, 0)
0x654E17 (draw-0/2/3: the old tail's id is asked first, then the new tail's).
Hand-written, EQUAL(assert): assert-1184 (tail data NULL), assert-1325 (lookup
this+0x30.GetPanel(0x7) pinned to 0), assert-1201 (2 nodes, NULL in the first:
the second GetTail 0x654D6E reads the node the removal left). SummonPopup's own
assert 1139 keeps NULL out of a real stack.
NOT tested: 0x654D9E and 0x654DEE ask GetPanel the same id again that 0x654D93
just answered; no panel is added or removed in between, so a real CUIManager
answers twice alike. Dead after the noreturn 0x780C00: 0x654CFC, 0x654D28,
0x654D8A, 0x654DB3, 0x654E03.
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
    # the removal leaves the first node as the tail and it holds NULL: the
    # second GetTail answers NULL - assert 1201 at 0x654D75 (UTIL_ASSERT ours).
    'assert-1201': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2, 'this.m_lPopupStack.n0.data': 0,
                                       'this.m_lPopupStack.n1.data.m_nID': 8}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
