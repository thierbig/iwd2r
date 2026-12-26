"""0x4D6120 CUIControlSlider::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches 0x4D62D4, 0x4D62F1, 0x4D62F8, 0x4D6313, 0x4D6326, 0x4D633E,
0x4D6345, 0x4D634C.
"""
import world

CASE = world.case(0x4D6120, 603, 'CUIControlSlider', 'CUIControlSlider::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.m_nKnobOffsetY': 3}},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 7, 'set': {'this.m_nKnobOffsetY': 3, 'this.m_nKnobFrame': 85, 'this.m_nValue': 85}},
    'draw-5': {'seed': 7, 'set': {'this.m_bKnobEnabled': 1, 'this.m_nKnobOffsetY': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
