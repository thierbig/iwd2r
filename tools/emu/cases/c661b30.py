"""0x661B30 CScreenSinglePlayer::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
Without the fix (commit 0bd7ce2c7) the set draw-4 differs.

5 sets written by hand, each with a popup stack of one node:
  'id-0'        popup id 0: nothing is done, the lock is released
  'id-3'        id 3: DismissPopup, the lock released by Unlock and then
                by the destructor (0x661C33)
  'id-7'        id 7: DismissPopup, the original lets only the destructor
                release the lock (0x661C3C); ours calls Unlock first, a
                second release is a no-op there
  'id-minus-1'  id -1: the compare is unsigned (cmp eax,0xa / ja at
                0x661BA9), so a negative id takes the default arm too
  'no-popup'    an empty popup stack: the assertion (original line 1555,
                call at 0x661B72)

Two of the search's sets pin the id of a third node that their seed does
not make the top popup: draw-4 runs the default arm with the id its seed
drew, draw-2 the assertion of 'no-popup'.
Together 24 of the 26 blocks. Not reached: 0x661B77 and 0x661C5B, the
dead add esp behind the two noreturn asserts.
Not tested here: what DismissPopup (0x661640) and OnLogoutButtonClick
(0x6653D0, inlined by the original at 0x661BB9) do; both are stubs here
and have cases of their own.
"""

import world

CASE = world.case(0x661B30, 345, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.m_nID': 10,
    }},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6}},
    'draw-4': {'seed': 5, 'set': {'this.m_lPopupStack.n2.data.m_nID': 3}},
    'draw-5': {'seed': 3, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'SummonPopup#0.ret': 2,
    }},
    'draw-6': {'seed': 37, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
    'id-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 0}},
    'id-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 3}},
    'id-7': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 7}},
    'id-minus-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': -1}},
    'no-popup': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
