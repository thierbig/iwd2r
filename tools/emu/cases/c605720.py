"""0x605720 CUIControlButtonConnection605570::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 18 of the 22
basic blocks of the original.
No set reaches the assertions at 0x60574B, 0x605798.
"""
import world

CASE = world.case(0x605720, 281, 'CUIControlButtonConnection605570', 'CUIControlButtonConnection605570::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 2}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 1}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 2}},
    'draw-3': {'seed': 17, 'set': {'this.m_nID': 1}},
    'draw-4': {'seed': 2, 'set': {'this.m_nID': 1}},
    'draw-5': {'seed': 3, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
