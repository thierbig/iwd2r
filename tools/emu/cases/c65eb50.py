"""0x65EB50 CUIControlButtonSaveScreenShot::OnLButtonDoubleClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.
No set reaches the assertion at 0x65EB63.
"""
import world

CASE = world.case(0x65EB50, 70, 'CUIControlButtonSaveScreenShot', 'CUIControlButtonSaveScreenShot::OnLButtonDoubleClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
