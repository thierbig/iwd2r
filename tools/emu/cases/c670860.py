"""0x670860 CUIControlButtonStart670770::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x670870.
"""
import world

CASE = world.case(0x670860, 51, 'CUIControlButtonStart670770', 'CUIControlButtonStart670770::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
