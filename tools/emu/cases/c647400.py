"""0x647400 CScreenMovies::OnKeyDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 25
basic blocks of the original.
No set reaches the assertion at 0x6474A2. No set reaches 0x647420
(CUIManager::OnKeyDown), 0x6474E1, 0x6474FD.

Without the fix (commit 764efe37f) the sets draw-0, draw-1, draw-2, draw-3,
draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x647400, 257, 'CScreenMovies', 'CScreenMovies::OnKeyDown')

SETS = {
    'draw-0': {'seed': 8, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-2': {'seed': 7, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-3': {'seed': 8, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_pMovies': 0,
    }},
    'draw-4': {'seed': 12, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-5': {'seed': 28, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
