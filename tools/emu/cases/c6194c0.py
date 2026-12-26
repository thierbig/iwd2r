"""0x6194C0 CUIControlButtonCharGenAbilitiesPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 24 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x6194C0, 543, 'CUIControlButtonCharGenAbilitiesPlusMinus', 'CUIControlButtonCharGenAbilitiesPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 868, 'set': {'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1}},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 868, 'set': {
        'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1,
        'GetDeny#0.out2.m_baseStats.m_WISBase': 2054,
    }},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 868, 'set': {'GetDeny#0.ret': 2052}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
