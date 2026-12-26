"""0x4E59E0 CUIControlEditScrollBar::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 23
basic blocks of the original.
No set reaches 0x4E5AA5 (CUIPanel::GetControl), 0x4E5ABA, 0x4E5ACA, 0x4E5AD8,
0x4E5AEE, 0x4E5AF0, 0x4E5AFC, 0x4E5B03, 0x4E5B0B, 0x4E5B10, 0x4E5B2E, 0x4E5B35,
0x4E5B3D.
"""
import world

CASE = world.case(0x4E59E0, 378, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnScroll')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0, 'set': {
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_892': 4294967295,
    }},
    'draw-2': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
