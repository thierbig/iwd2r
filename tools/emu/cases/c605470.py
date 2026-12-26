"""0x605470 CUIControlButtonConnection6052A0::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
No set reaches the assertion at 0x60549B.
"""
import world

CASE = world.case(0x605470, 245, 'CUIControlButtonConnection6052A0', 'CUIControlButtonConnection6052A0::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 512},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-4': {'seed': 8, 'set': {'this.m_pPanel.m_nID': 55, 'UpdatePopupPanel#0.ret': 1}},
    'draw-5': {'seed': 8, 'set': {'this.m_pPanel.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
