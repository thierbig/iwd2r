"""0x66A580 CScreenSpellbook::TimerSynchronousUpdate, in a made-up world (tools/emu/world.py).

9 sets: the 5 search sets plus 3 steered null sets; they reach 32 of the
39 basic blocks of the original, all EQUAL.
Assertions 0x66A60E (GetPanel(3) NULL, line 2638), 0x66A644 (GetControl(5)
NULL, line 2641) and 0x66A66D (GetTopPopup() NULL, line 2323) are now
reached (EQUAL(assert)).
Missed 0x66A623, 0x66A659, 0x66A683, 0x66A6BC, 0x66A6C9, 0x66A6E1 are the
add-esp,0x10 continuations right behind noreturn UtilAssert 0x780C00 calls,
dead by construction.
0x66A6A2 needs m_pNodeTail==0 while m_nCount>0: the fixture's list draw
always links the tail to the last placed node when count>0, and raw-offset
set pins like 'this+0x54a' are silent no-ops (set pins are draw-time key
lookups; only sh.fix speaks raw offsets).  It is the two-instruction
xor esi,esi / jmp 0x66A66D shortcut for an empty GetTailPosition and merges
into the already-covered 2323 assert, so it hides nothing.

Without the fix (0x66A6A6, an unknown popup) the set draw-1 differs.
"""
import world

CASE = world.case(0x66A580, 396, 'CScreenSpellbook', 'CScreenSpellbook::TimerSynchronousUpdate')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 50,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
    'draw-3': {'seed': 9, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
    'draw-4': {'seed': 13, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
    }},
    'panel3-null': {'seed': 888, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this+0x30.GetPanel(0x3)': 0,
    }},
    'done-null': {'seed': 888, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this+0x30.GetPanel(0x3).GetControl(0x5)': 0,
    }},
    'taildata-null': {'seed': 888, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n1.data': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
