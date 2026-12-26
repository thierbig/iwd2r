"""0x5FDB20 CScreenConnection::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module; they reach 143 of the 241
basic blocks of the original.
No set reaches the assertions at 0x5FDB86, 0x5FDF48, 0x5FE03F, 0x5FE24B,
0x5FE498, 0x5FE4EF, 0x5FE5F8. No set reaches 0x5FDC51, 0x5FDC5D, 0x5FDFF0,
0x5FE1B3, 0x5FE1CA, 0x5FE1DE, 0x5FE1F3, 0x5FE21E, 0x5FE2E5, 0x5FE2F0, 0x5FE2F8,
0x5FE2FF, 0x5FE307, 0x5FE30E and 69 further blocks.

Without the fix (0x5FE0A6, the password went into the option Player Name) the
sets draw-0, draw-8 differ.

Left out: starting a network game (the direct play parts are not in ours).
"""
import world

CASE = world.case(0x5FDB20, 3483, 'CScreenConnection', 'CScreenConnection::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
    'draw-1': {'seed': 0, 'set': {'IsDoneButtonClickable#0.ret': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 7, 'IsDoneButtonClickable#0.ret': 1}},
    'draw-3': {'seed': 5, 'set': {'this.m_lPopupStack.count': 3}},
    'draw-4': {'seed': 22, 'set': {'this.m_lPopupStack.n1.data.m_nID': 5}},
    'draw-5': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 24, 'this.field_FB4': 3}},
    'draw-6': {'seed': 0, 'set': {'this.m_lPopupStack.count': 2, 'IsDoneButtonClickable#0.ret': 1}},
    'draw-7': {'seed': 37, 'set': {'this.m_nProtocol': 0}},
    'draw-8': {'seed': 3, 'set': {'CreatePlayer#0.ret': 0}},
    'draw-9': {'seed': 5, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.cNetwork.m_bConnectionInitialized': 1,
    }},
    'draw-10': {'seed': 5},
    'draw-11': {'seed': 22},
    'draw-12': {'seed': 37},
    'draw-13': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 24}},
    'draw-14': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 24, 'this.field_FB4': 2}},
    'draw-15': {'seed': 0},
    'draw-16': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
