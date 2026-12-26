"""0x4D6120 CUIControlSlider::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 29 of the 30
basic blocks of the original.
No set reaches 0x4D62F1.
"""
import world

CASE = world.case(0x4D6120, 603, 'CUIControlSlider', 'CUIControlSlider::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 701, 'set': {'this.m_nRenderCount': 1}},
    'draw-1': {'seed': 34, 'set': {'this.m_nRenderCount': 2}},
    'draw-2': {'seed': 0, 'set': {'this.m_nRenderCount': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_nRenderCount': 2}},
    'draw-4': {'seed': 38, 'set': {'this.m_nRenderCount': 2}},
    'draw-5': {'seed': 1, 'set': {'this.m_nRenderCount': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
