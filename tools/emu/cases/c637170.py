"""0x637170 CScreenJournal::DismissPopup, in a made-up world (tools/emu/world.py).

11 sets: six search draws plus five hand-steered sets through the
assertion arms the draws never reach (the original inlines ShowPopupPanel,
EnablePopupPanel and UpdatePopupPanel, so their NULL guards are blocks of
this function): a NULL RemoveTail result (0x6371A7, assert line 1477), a
NULL first ShowPopupPanel lookup (0x6371D3, assert line 1217, the pure
GetPanel question `this+0x30.GetPanel(0x1234)` answered 0 - a ret script
on the stub name does nothing, the answer is drawn by question tag), a
NULL GetTail result (0x637235, assert line 1494), a NULL second
ShowPopupPanel lookup (0x63725E, line 1217, question
`this+0x30.GetPanel(0x7)` answered 0), and the UpdatePopupPanel switch
default (0x637313, assert line 1346) for a tail panel id outside
{7, 8, 9, 50} - the same ids the original's jump table at 0x637330 routes
to the assert. They reach 36 of the 45 basic blocks. The nine remaining:
0x6371BC / 0x6371E8 / 0x63724A / 0x637273 / 0x6372C3 / 0x6372F6 /
0x637329 are the add-esp tails after UtilAssert calls that never return
(dead in the original too), and 0x6372AE (EnablePopupPanel's guard, line
1261) plus 0x6372E1 (UpdatePopupPanel's own guard, line 1333) re-look-up
the tail panel by the SAME question the second ShowPopupPanel lookup just
asked - a pure lookup answers alike, so either of those asserting means
0x63725E asserted first; never EQUAL.
"""
import world

CASE = world.case(0x637170, 448, 'CScreenJournal', 'CScreenJournal::DismissPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-1': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-5': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 8,
        'this.m_lPopupStack.n1.data.m_nID': 50,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    # RemoveTail (0x63719d) hands back a NULL panel: the inlined guard
    # asserts at 0x6371A7 with the original line 1477.
    'removed-null': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
    }},
    # The first inlined ShowPopupPanel lookup (0x6371c8) returns NULL and
    # the guard asserts at 0x6371D3 with line 1217: the pure GetPanel
    # question for the removed panel's id answered 0.
    'removed-panel-missing': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 0x1234,
        'this+0x30.GetPanel(0x1234)': 0,
    }},
    # The stack still has an entry after RemoveTail but that tail node's
    # panel pointer is NULL: the guard at 0x637235 fires with line 1494.
    'new-tail-null': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data': 0,
        'this.m_lPopupStack.n1.data.m_nID': 7,
    }},
    # The new tail panel exists, but the second inlined ShowPopupPanel
    # lookup (0x637253) is steered NULL and asserts at 0x63725E (line 1217):
    # the pure GetPanel question for the tail id answered 0.  The popped
    # tail (n1) must stay registered, so it takes the distinctive id.
    'tail-panel-missing': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 0x1234,
        'this+0x30.GetPanel(0x7)': 0,
    }},
    # A registered tail panel whose id is outside {7, 8, 9, 50} runs the
    # inlined UpdatePopupPanel switch into its default assert at 0x637313
    # (line 1346); the jump table at 0x637330 sends 44 (= 0x2c) there.
    'default-assert': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 44,
        'this.m_lPopupStack.n1.data.m_nID': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
