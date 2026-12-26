"""0x5EF130 CUIControlButtonCharacterAppearanceRight::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 31 of the 34
basic blocks of the original.
No set reaches the assertion at 0x5EF16B. No set reaches 0x5EF228.
"""
import world

CASE = world.case(0x5EF130, 563, 'CUIControlButtonCharacterAppearanceRight', 'CUIControlButtonCharacterAppearanceRight::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 0, 'set': {'GetDeny#0.ret': 5}},
    'draw-4': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
