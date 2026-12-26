"""0x4D8A90 CUIControlEdit::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 61 of the 65
basic blocks of the original.
No set reaches 0x4D8AC8, 0x4D8B4E, 0x4D8C9D, 0x4D8D86.
A negative odd size (no such control exists) is left out: the original halves
it with sar (0x4D8F11), ours with a division, one pixel apart.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1, draw-5, draw-6
differ.
"""
import world

CASE = world.case(0x4D8A90, 1498, 'CUIControlEdit', 'CUIControlEdit::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 1, 'set': {'this.m_nVisibleIndex': 85}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
