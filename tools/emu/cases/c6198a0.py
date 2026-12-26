"""0x6198A0 CUIControlButtonCharGenAbilitiesStore::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 12
basic blocks of the original.
No set reaches the assertion at 0x61990E. No set reaches 0x6198BA
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x6198A0, 301, 'CUIControlButtonCharGenAbilitiesStore', 'CUIControlButtonCharGenAbilitiesStore::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
