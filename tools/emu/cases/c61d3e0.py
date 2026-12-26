"""0x61D3E0 CUIControlButtonCharGenAppearanceLeft::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 28 of the 32
basic blocks of the original.
No set reaches the assertion at 0x61D418. No set reaches 0x61D437
(CGameObjectArray::GetDeny), 0x61D4C7.
"""
import world

CASE = world.case(0x61D3E0, 534, 'CUIControlButtonCharGenAppearanceLeft', 'CUIControlButtonCharGenAppearanceLeft::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 665},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
