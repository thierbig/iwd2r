"""0x6228A0 CUIControlButtonCharGenBiographyRevert::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 25 of the 28
basic blocks of the original.
No set reaches the assertion at 0x6228CC. No set reaches 0x6228FD
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x6228A0, 537, 'CUIControlButtonCharGenBiographyRevert', 'CUIControlButtonCharGenBiographyRevert::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
