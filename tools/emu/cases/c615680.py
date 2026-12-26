"""0x615680 CUIControlButtonCharGenImport::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
No set reaches 0x6156D7 (CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x615680, 244, 'CUIControlButtonCharGenImport', 'CUIControlButtonCharGenImport::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
