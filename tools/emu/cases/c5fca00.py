"""0x5FCA00 CScreenConnection::OnLoadGameButtonClick, in a made-up world (tools/emu/world.py).

13 sets: 10 found by the search in that module plus 3 pure-lookup pins;
they reach 101 of the 108 basic blocks of the original.  The pin keys are
the bare nested tags that CUIManager::GetPanel/CUIPanel::GetControl
answer (same question, same answer): GetControl(0x0/0x4/0x1): 0 fires
the three control asserts at 0x5FCAB2/0x5FCB1A/0x5FCB80 (ids 0, 4, 1 are
pushed at 0x5FCAA2, 0x5FCB09, 0x5FCB71).  Still unreached: the two
asserts whose guard members our headers do not name -- 0x5FCA8A (tests
[chitin+0x1c54]+0x1bb2 for NULL) and 0x5FCE8B (tests chitin+0x1c70) --
and the five epilogue cleanup blocks 0x5FCA9F/0x5FCAC7/0x5FCB2F/
0x5FCB95/0x5FCEA0 that follow the noreturn UtilAssert 0x780C00 and are
therefore never entered.
"""
import world

CASE = world.case(0x5FCA00, 1397, 'CScreenConnection', 'CScreenConnection::OnLoadGameButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'fix': {}},
    'draw-1': {'seed': 14, 'fix': {}},
    'draw-2': {'seed': 4, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 6, 'fix': {}},
    'draw-5': {'seed': 30, 'fix': {}},
    'draw-6': {'seed': 189, 'fix': {}},
    'draw-7': {'seed': 2, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}, 'fix': {}},
    'draw-8': {'seed': 14, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-9': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'ctl-null-done': {'seed': 6, 'set': {'this+0x30.GetPanel(0x6).GetControl(0x0)': 0}},
    'ctl-null-4': {'seed': 4, 'set': {'this+0x30.GetPanel(0x6).GetControl(0x4)': 0}},
    'ctl-null-1': {'seed': 14, 'set': {'this+0x30.GetPanel(0x6).GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
