"""0x4C1430 CPersistantEffectElectricDeath::AIUpdate, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 22 of the 26
basic blocks of the original.
"""
import world

CASE = world.case(0x4C1430, 447, 'CPersistantEffectElectricDeath', 'CPersistantEffectElectricDeath::AIUpdate', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 2, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-5': {'seed': 0, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-6': {'seed': 9, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-7': {'seed': 3},
    'draw-8': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
