"""0x636530 CScreenJournal::OnKeyDown, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 46 of the 90
basic blocks of the original.
No set reaches the assertions at 0x636798, 0x6367D3. No set reaches 0x6365B1
(CGameJournal::SaveAll), 0x6365C7, 0x63660B, 0x636615, 0x63661A, 0x636624,
0x63662B (CScreenJournal::OnCancelButtonClick), 0x636632, 0x636637, 0x63664B,
0x636650, 0x63665E, 0x636669, 0x636671 and 26 further blocks.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-5 differ.
"""
import world

CASE = world.case(0x636530, 921, 'CScreenJournal', 'CScreenJournal::OnKeyDown')

SETS = {
    'draw-0': {'seed': 15, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'chitin.m_pObjectGame.m_pKeymap[6]': 0,
        'this.m_pVirtualKeysFlags[5]': 2,
        'chitin.m_pObjectGame.m_pKeymap[0]': 2,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 8,
        'this.m_pVirtualKeysFlags[5]': 4294967248,
    }},
    'draw-2': {'seed': 16, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 8}},
    'draw-3': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 8,
        'this.m_pVirtualKeysFlags[5]': 4294967248,
        'chitin.m_pObjectGame.m_pKeymap[4]': 371,
    }},
    'draw-4': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 29}},
    'draw-5': {'seed': 15, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_pVirtualKeysFlags[1]': 371,
    }},
    'draw-6': {'seed': 14, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 29}},
    'draw-7': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
