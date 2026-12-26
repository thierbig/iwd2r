"""0x61A630 CUIControlScrollBarCharGenSkills::InvalidateItems, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
No set reaches the assertion at 0x61A65C. No set reaches 0x61A6A6
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x61A630, 279, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
