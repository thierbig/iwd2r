"""0x55E130 IcewindCGameEffectCastingGlow::ApplyEffect, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 102 of the 111
basic blocks of the original.
"""
import world

CASE = world.case(0x55E130, 1789, 'IcewindCGameEffectCastingGlow', 'IcewindCGameEffectCastingGlow::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_dwFlags': 2}},
    'draw-1': {'seed': 2, 'set': {'this.m_dwFlags': 4}},
    'draw-2': {'seed': 3, 'set': {'this.m_dwFlags': 6}},
    'draw-3': {'seed': 4, 'set': {'this.m_dwFlags': 8}},
    'draw-4': {'seed': 5, 'set': {'this.m_dwFlags': 7}},
    'draw-5': {'seed': 7, 'set': {'this.m_dwFlags': 5}},
    'draw-6': {'seed': 19, 'set': {'this.m_dwFlags': 3}},
    'draw-7': {'seed': 0, 'set': {'this.m_dwFlags': 1}},
    'draw-8': {'seed': 6, 'set': {'this.m_dwFlags': 4}},
    'draw-9': {'seed': 8, 'set': {'this.m_dwFlags': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
