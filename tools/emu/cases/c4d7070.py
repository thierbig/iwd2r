"""0x4D7070 CUIControlEdit::OnRButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
No set reaches 0x4D70DD.
"""
import world

CASE = world.case(0x4D7070, 187, 'CUIControlEdit', 'CUIControlEdit::OnRButtonDown')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
