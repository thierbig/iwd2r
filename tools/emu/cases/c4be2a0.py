"""0x4BE2A0 CGameEffectApplyEffect::ApplyEffect, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 55 of the 67
basic blocks of the original.
"""
import world

CASE = world.case(0x4BE2A0, 828, 'CGameEffectApplyEffect', 'CGameEffectApplyEffect::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 27},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 14, 'set': {'this.m_dwFlags': 2}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 14, 'set': {'this.m_dwFlags': 5}},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 14, 'set': {
        'CGameSprite->GetAIType#0.ret.m_nAlignment': 1,
        'CGameSprite->GetAIType#0.ret.m_nEnemyAlly': 33,
    }},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
