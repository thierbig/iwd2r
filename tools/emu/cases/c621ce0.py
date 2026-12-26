"""0x621CE0 CUIControlButtonMonkPaladinSpecializationSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 18
basic blocks of the original.
No set reaches 0x621D20 (CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x621CE0, 348, 'CUIControlButtonMonkPaladinSpecializationSelection', 'CUIControlButtonMonkPaladinSpecializationSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
