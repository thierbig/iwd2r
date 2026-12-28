"""0x63A100 CScreenKeymaps::DismissPopup, in a made-up world (tools/emu/world.py).

9 sets; they reach 32 of the 39 basic blocks of the original, all EQUAL
(assert-terminated EQUALs included).
Reached by steering: the UtilAssert head 0x63A137 (RemoveTail NULL, ours line
941) via tail-null's n0.data=0; 0x63A1DB (second GetTail NULL, ours 954) via
popup2-null's n1.data=0; the clean exit 0x63A279 (UpdatePopupPanel switch
takes case 1) via id1-clean-exit.  Missed by construction: 0x63a14c/0x63a1b0/
0x63a1f0/0x63a24d/0x63a276 are the add esp,0x10 tails behind the noreturn
UtilAssert 0x780C00 calls.
Unreachable in the original BY CONSTRUCTION: 0x63A19B (assert 1375) and
0x63A238 (assert 1450) each guard a CUIManager::GetPanel result that the
same path already dereferences unchecked - to 0x63A19B the main panel found
at 0x63a175 goes straight into InvalidateRect at 0x63a17e (CUIPanel::
InvalidateRect 0x4d3810 reads [ecx+0xf4]); to 0x63A238 the popup found at
0x63a1f9 goes into SetActive at 0x63a204 (0x4d3980 writes [ecx+0xf4]) - so
a null result faults there and the assert head never runs. The two calls
share one PURE tag, so no set can make the first non-null and the second
null; pinning it to 0 indeed just ERRORs ours' inline-ok stub (last PC
0x4d3980). Ours faults identically in a real process (pMainPanel->
InvalidateRect(NULL) / pPanel->SetActive are equally unguarded).
"""
import world

CASE = world.case(0x63A100, 381, 'CScreenKeymaps', 'CScreenKeymaps::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 6,
    }},
    'draw-3': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'tail-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
    }},
    'main-panel-null': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
    }},
    'popup2-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n1.data': 0,
    }},
    'popup2-panel-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n0.data.m_nID': 4,
    }},
    'id1-clean-exit': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_lPopupStack.n1.data.m_nID': 6,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
