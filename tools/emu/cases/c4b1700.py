"""0x4B1700 CGameEffectSparkle::ApplyEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 28 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x4B1700, 605, 'CGameEffectSparkle', 'CGameEffectSparkle::ApplyEffect', real=('CGameObject::GetPos',), clean=True)

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_dwFlags': 3}},
    'draw-1': {'seed': 2, 'set': {'this.m_dwFlags': 1}},
    'draw-2': {'seed': 12, 'set': {'this.m_dwFlags': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_dwFlags': 3, 'arg0.m_animation.m_animation': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_dwFlags': 3}},
    'draw-5': {'seed': 1, 'set': {'this.m_dwFlags': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
