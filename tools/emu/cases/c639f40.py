"""0x639F40 CScreenKeymaps::SummonPopup, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 31 of the 44
basic blocks of the original.
Still missed: the 0x55f/0x63f asserts at 0x639F7B/0x639F9A and the
shared UtilAssert call 0x639FD6, the m_nID!=1 asserts at 0x63A0B7/
0x63A0E2, and the add-esp tails behind the noreturn UtilAssert calls
(0x639FAF, 0x639FDB, 0x63A00E, 0x63A045, 0x63A065, 0x63A0CC, 0x63A0F8)
— every one assert machinery; the steer sets prove both sides agree on
each fired assert (EQUAL(assert)).
"""
import world

CASE = world.case(0x639F40, 446, 'CScreenKeymaps', 'CScreenKeymaps::SummonPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 14, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 13, 'set': {'this.m_lPopupStack.count': 1}},
    # steer the GetPanel NULL asserts: GetPanel is a pure callee keyed by its
    # receiver+args question (`GetPanel#k.ret` is a silent no-op), and the
    # count fork at 639f65 reads m_lPopupStack.count at [ebx+0x45a] — nonzero
    # takes the GetTail path, where 639fbb asks GetPanel(tail-panel.m_nID=4):
    # gp0's pin NULLs that answer and fires the 0x5aa assert at 639fd6 (via
    # 639fc6). gp2 empties the stack so the fork falls through to the constant
    # GetPanel(0x4) at 639f70 with that answer NULL — both sides run it EQUAL
    # (the 0x55f/639f7b assert path does not register as reached). gp1 pins
    # GetPanel(0x1) NULL, firing the 0x645 assert at 63a009; nid pins the
    # fetched panel's m_nID to 5, firing the 63a060 id assert. Still
    # unreachable: 639f9a (needs the tail node's data
    # NULL, the fixture plants a live panel), 63a030 (needs GetPanel(0x5) NULL
    # but that question only exists once some panel's m_nID is 5, and that
    # panel then fails 63a04c first), 63a0b7/63a0e2 (need the panel through
    # 63a0ac to have m_nID != 1 while 63a04c demands == 1), and the add-esp
    # tails behind noreturn UtilAssert calls (639faf, 639fdb, 63a00e, 63a045,
    # 63a065, 63a0cc, 63a0f8).
    'steer-gp0': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x4)': 0}},
    'steer-gp1': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x1)': 0}},
    'steer-gp2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 0, 'this+0x30.GetPanel(0x4)': 0}},
    'steer-nid': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x1).m_nID': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
