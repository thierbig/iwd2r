"""0x627700 CScreenInventory::SummonPopup, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 47 of the 60
basic blocks of the original.
"""
import world

CASE = world.case(0x627700, 580, 'CScreenInventory', 'CScreenInventory::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 6, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}, 'fix': {}},
    'draw-2': {'seed': 26, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7).m_nID': 5}, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {}},
    'draw-5': {'seed': 29, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {
        'CheckEnableButtons#1.ret': 46,
        'this.m_nNumErrorButtons': 3,
        'ResetPopupPanel#0.ret': 3,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # steer the GetPanel NULL asserts (62776b after GetPanel(0x0), 6277a8 after
    # the first GetPanel(0x6)): GetPanel is a pure callee, keyed by its
    # receiver+args question (this+0x30.GetPanel(0x0)) — a `GetPanel#0.ret` pin
    # is a silent no-op. The same question always gets the same answer, so the
    # asserts after the later GetPanel(0x6) re-fetches (6277e8, 627838, 627871)
    # and the GetControl assert behind them (6278ea) stay unreachable: making
    # the first 0x6 question NULL ends the run there. 627741 guards GetTail,
    # an inlined list read with no stub.
    'steer-gp0': {'seed': 6, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x0)': 0}},
    'steer-gp1': {'seed': 6, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x6)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
