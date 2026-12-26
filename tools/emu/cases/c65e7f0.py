"""0x65E7F0 CUIControlButtonSaveCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
No set reaches the assertion at 0x65E800. No set reaches 0x65E89D.
"""
import world

CASE = world.case(0x65E7F0, 177, 'CUIControlButtonSaveCancel', 'CUIControlButtonSaveCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
