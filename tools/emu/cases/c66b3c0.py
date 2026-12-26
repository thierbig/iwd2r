"""0x66B3C0 CScreenSpellbook::SummonPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 45 of the 68
basic blocks of the original.
No set reaches the assertions at 0x66B401, 0x66B42B, 0x66B461, 0x66B496,
0x66B53A, 0x66B588, 0x66B5BE, 0x66B5E7, 0x66B625, 0x66B64F. No set reaches
0x66B621, 0x66B63B, 0x66B648.
"""
import world

CASE = world.case(0x66B3C0, 687, 'CScreenSpellbook', 'CScreenSpellbook::SummonPopup')

SETS = {
    'draw-0': {'seed': 33, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'SetEnabled#0.ret': 4294967294, 'arg0': 3}},
    'draw-4': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
