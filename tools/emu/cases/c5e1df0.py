"""0x5E1DF0 CScreenCharacter::DismissPopup, in a made-up world (tools/emu/world.py).

7 sets: the 4 search draws plus focus-null, n1-null-data and n0-null-data;
they reach 29 of the 34 basic blocks of the original.
focus-null pins m_cUIManager.m_pFocusedControl ([this+0x44]) to 0 so the
exe jumps to 0x5E1E15 instead of killing focus; n1-null-data makes the
RemoveTail'd tail hold no CUIPanel (0x5E1E2E assert) and n0-null-data makes
the new tail after the pop hold none (0x5E1EAF assert) — EQUAL(assert).
Still missed: 0x5E1E0E (fall-through-only), 0x5E1E43/0x5E1EC4/0x5E1F23
(dead tails after noreturn asserts), 0x5E1F0E (EnablePopupPanel's inlined
assert; a NULL GetPanel there derefs in ours' out-of-line ShowPopupPanel
first, NULL verdict — tried, removed).
"""
import world

CASE = world.case(0x5E1DF0, 341, 'CScreenCharacter', 'CScreenCharacter::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 29,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 24,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 52,
        'this.m_lPopupStack.n1.data.m_nID': 24,
        'this.m_lPopupStack.n2.data.m_nID': 55,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 54,
        'this.m_lPopupStack.n1.data.m_nID': 15,
        'this.m_lPopupStack.n2.data.m_nID': 15,
    }},
    'focus-null': {'seed': 0, 'set': {
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 5,
    }},
    'n1-null-data': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data': 0,
    }},
    'n0-null-data': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data': 0,
        'this.m_lPopupStack.n1.data.m_nID': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
