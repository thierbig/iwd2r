"""0x462470 CGameAIBase::ApplySpell, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 85 of the 107
basic blocks of the original. unreached: 0x46259d 0x4625b4 0x4625bd 0x4625ca 0x4625d2 0x4625d6 0x4625de 0x4625e0 0x462637 0x462684 0x4626a5 0x462767 0x4627a7 0x4627c1
"""
import world

CASE = world.case(0x462470, 1152, 'CGameAIBase', 'CGameAIBase::ApplySpell')

SETS = {
    'draw-0': {'seed': 43, 'set': {
        'GetAbilityEffect#1.ret.m_targetType': 2,
        'GetAbilityEffect#0.ret.m_targetType': 1,
    }},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 338, 'set': {'GetAbility#0.ret': 0}},
    'draw-4': {'seed': 17},
    'draw-5': {'seed': 43},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
