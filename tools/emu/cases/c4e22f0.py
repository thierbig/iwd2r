"""0x4E22F0 CUIControlTextDisplay::AdjustScrollBar, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 14
basic blocks of the original.
No set reaches 0x4E2384, 0x4E2392.
"""
import world

CASE = world.case(0x4E22F0, 167, 'CUIControlTextDisplay', 'CUIControlTextDisplay::AdjustScrollBar')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 765, 'set': {'this.field_A6A': 3}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 765},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 765, 'set': {
        'CUIControlScrollBar->InvalidateRect#0.ret': 0,
        'this.m_plstStrings.0xc': 0,
        'this.field_5A': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
