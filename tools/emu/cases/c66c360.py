"""0x66C360 CScreenSpellbook::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 6
basic blocks of the original.
No set reaches 0x66C363, 0x66C36D, 0x66C374
(CScreenSpellbook::OnCancelButtonClick), 0x66C37B.
"""
import world

CASE = world.case(0x66C360, 31, 'CScreenSpellbook', 'CScreenSpellbook::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
