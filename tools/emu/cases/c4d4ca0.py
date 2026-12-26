"""0x4D4CA0 CUIControlButton::OnMouseMove, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D4CA0, 201, 'CUIControlButton', 'CUIControlButton::OnMouseMove')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1, 'set': {'CUIControlButton->InvalidateRect#0.ret': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_pPanel.m_pManager.m_pWarp': None}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
