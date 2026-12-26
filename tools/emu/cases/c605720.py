"""0x605720 CUIControlButtonConnection605570::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 17 of the 22
basic blocks of the original.
No set reaches the assertion at 0x60574B. No set reaches 0x6057CA
(CScreenConnection::OnCancelButtonClick), 0x6057D1.
"""
import world

CASE = world.case(0x605720, 281, 'CUIControlButtonConnection605570', 'CUIControlButtonConnection605570::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 957},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
