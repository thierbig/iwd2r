"""0x615910 CUIControlButtonCharGenBack::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
No set reaches 0x615924 (CGameObjectArray::GetDeny), 0x61597F.
"""
import world

CASE = world.case(0x615910, 169, 'CUIControlButtonCharGenBack', 'CUIControlButtonCharGenBack::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
