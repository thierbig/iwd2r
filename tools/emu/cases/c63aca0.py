"""0x63ACA0 CUIControlButtonKeymap::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 35 of the 43
basic blocks of the original.
No set reaches the assertions at 0x63ACCC, 0x63AE86. No set reaches 0x63ADEA
(CScreenKeymaps::HandleKeyDown), 0x63ADF3, 0x63ADF8
(CScreenKeymaps::SummonPopup), 0x63AE1F.

Left out: a control number beyond the table of keys.
"""
import world

CASE = world.case(0x63ACA0, 584, 'CUIControlButtonKeymap', 'CUIControlButtonKeymap::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 3, 'set': {'this.m_pPanel.m_nID': 1}},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 476},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
