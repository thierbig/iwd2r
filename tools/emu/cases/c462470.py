"""0x462470 CGameAIBase::ApplySpell, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 69 of the 107
basic blocks of the original.
"""
import world

CASE = world.case(0x462470, 1152, 'CGameAIBase', 'CGameAIBase::ApplySpell')

SETS = {
    'draw-0': {'seed': 179, 'set': {
        'CheckAppropriateTarget#0.ret': 3,
        'GetAbilityEffect#0.ret.m_targetType': 3,
    }},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 19, 'set': {'GetAbilityEffect#0.ret.m_targetType': 2}},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
