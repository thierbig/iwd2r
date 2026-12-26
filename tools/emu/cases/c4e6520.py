"""0x4E6520 CUIControlButtonPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E6520, 82, 'CUIControlButtonPlusMinus', 'CUIControlButtonPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nMouseButtons': 3}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 1, 'set': {'this.m_bActive': 1, 'this.m_nMouseButtons': 3}},
    'draw-5': {'seed': 3, 'set': {'OnLButtonDown#0.ret': 1, 'this.m_bActive': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
