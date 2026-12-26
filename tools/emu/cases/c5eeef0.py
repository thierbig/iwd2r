"""0x5EEEF0 CUIControlButtonCharacterAppearanceLeft::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 31 of the 34
basic blocks of the original.
No set reaches the assertion at 0x5EEF2B. No set reaches 0x5EEFE8.
"""
import world

CASE = world.case(0x5EEEF0, 567, 'CUIControlButtonCharacterAppearanceLeft', 'CUIControlButtonCharacterAppearanceLeft::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nSelectedCharacter': 2, 'GetDeny#0.ret': 4}},
    'draw-4': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
