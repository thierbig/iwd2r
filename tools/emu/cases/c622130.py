"""0x622130 CUIControlButtonCharGenSubRaceSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 24
basic blocks of the original.
No set reaches 0x622170 (CGameObjectArray::GetDeny), 0x622204.
"""
import world

CASE = world.case(0x622130, 465, 'CUIControlButtonCharGenSubRaceSelection', 'CUIControlButtonCharGenSubRaceSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
