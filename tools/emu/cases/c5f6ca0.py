"""0x5F6CA0 CUIControlScrollBarCharacterFeats::InvalidateItems, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
No set reaches the assertion at 0x5F6CCC. No set reaches 0x5F6D16
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x5F6CA0, 279, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
