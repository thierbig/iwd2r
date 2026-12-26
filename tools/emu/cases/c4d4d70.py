"""0x4D4D70 CUIControlButton::OnLButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D4D70, 145, 'CUIControlButton', 'CUIControlButton::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3, 'set': {'FrameSet#0.ret': 3, 'this.field_662': 1, 'this.m_nPressedFrame': 2}},
    'draw-4': {'seed': 3, 'set': {'this.field_662': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
