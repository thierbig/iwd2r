"""0x5EA9F0 CUIControlButtonCharacter5EA900::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.
No set reaches the assertion at 0x5EAA00.
"""
import world

CASE = world.case(0x5EA9F0, 51, 'CUIControlButtonCharacter5EA900', 'CUIControlButtonCharacter5EA900::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
