"""0x4B9AA0 CGameEffectFeatCleave::ApplyEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 43 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x4B9AA0, 969, 'CGameEffectFeatCleave', 'CGameEffectFeatCleave::ApplyEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 2, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-4': {'seed': 22},
    'draw-5': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
