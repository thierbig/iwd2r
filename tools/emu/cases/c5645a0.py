"""0x5645A0 IcewindCGameEffectDominate::ApplyEffect, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 38 of the 90
basic blocks of the original.
"""
import world

CASE = world.case(0x5645A0, 1586, 'IcewindCGameEffectDominate', 'IcewindCGameEffectDominate::ApplyEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 526},
    'draw-4': {'seed': 18, 'set': {'this.m_dwFlags': 0}},
    'draw-5': {'seed': 18, 'set': {'this.m_dwFlags': 3}},
    'draw-6': {'seed': 18},
    'draw-7': {'seed': 12},
    'draw-8': {'seed': 19},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
