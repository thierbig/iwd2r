"""0x61A090 CUIControlButtonCharGenAbilitiesAllocate::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 9
basic blocks of the original.
No set reaches 0x61A0A7 (CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x61A090, 159, 'CUIControlButtonCharGenAbilitiesAllocate', 'CUIControlButtonCharGenAbilitiesAllocate::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
