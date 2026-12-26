"""0x63DC30 CScreenLoad::SummonPopup, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 35 of the 46
basic blocks of the original. Not reached: 63dc86/63dcb0/63dce6/63dd1d/
63dd40/63ddb1/63dddf are the dead `add esp,0x10` tails after `call 0x780c00`
(the assert ends the run); 63dc71 needs a null tail list-node value (nodes are
always placed); 63dc9b needs GetPanel to answer null for the tail panel, whose
id sits behind a placed node and is not steerable; 63dd9c needs GetPanel null
at a later use of the same panel id (it is a pure lookup: same question, same
answer, so the null fires at the Reset use instead); 63ddc9 needs a panel id
outside 1..2 to reach UpdatePopupPanel, but the Reset switch asserts first.
"""
import world

CASE = world.case(0x63DC30, 441, 'CScreenLoad', 'CScreenLoad::SummonPopup')

SETS = {
    'draw-0': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-6': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 12,
        'this+0x30.GetPanel(0xc)': 0}},
    'draw-7': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 12,
        'this+0x30.GetPanel(0xc).m_nID': 5, 'this+0x30.GetPanel(0x5)': 0}},
    'draw-8': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 12,
        'this+0x30.GetPanel(0xc).m_nID': 5}},
    'draw-9': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 2,
        'this+0x30.GetPanel(0x2).m_nID': 2}},
    'draw-10': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 1,
        'this+0x30.GetPanel(0x1).m_nID': 1}},
    'draw-11': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.m_nID': 3, 'this+0x30.GetPanel(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
