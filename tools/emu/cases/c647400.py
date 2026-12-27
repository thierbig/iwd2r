"""0x647400 CScreenMovies::OnKeyDown, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 22 of the 25
basic blocks of the original.
The three new sets: 'nokeys' (arg0=0 takes the 0x64740B early-out to
the 0x6474FD epilogue), 'two-keys' (arg0=2, the loop back-edge
0x6474F5 jumps to 0x647420, which first entry only falls through to),
'done-null-options' (chitin.m_pEngineOptions=0 fires the SelectEngine
guard assert at 0x6474A2, exe __LINE__ 838 / ours CScreenMovies.cpp
368). Still missed: 0x647474 and 0x6474B7 are the `add esp` tails
behind the noreturn UtilAssert 0x780C00; 0x6474E1 continues into
`mov edx,[ecx]` on that NULL, so the original would fault there - no
EQUAL set can reach it.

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
    'nokeys': {'seed': 0, 'set': {'arg0': 0}},
    'two-keys': {'seed': 8, 'set': {
        'arg0': 2,
        'this.m_pVirtualKeysFlags[0]': 9,
        'this.m_pVirtualKeysFlags[1]': 44,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'done-null-options': {'seed': 8, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.m_pEngineOptions': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
