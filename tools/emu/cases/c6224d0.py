"""0x6224D0 CUIControlButtonCharGenBiography::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 13
basic blocks of the original.
No set reaches the assertion at 0x6224FB. No set reaches 0x62251A
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x6224D0, 169, 'CUIControlButtonCharGenBiography', 'CUIControlButtonCharGenBiography::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
