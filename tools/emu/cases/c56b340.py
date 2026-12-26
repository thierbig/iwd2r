"""0x56B340 IcewindCGameEffectRestoration::sub_56B340, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 24 of the 31
basic blocks of the original.
"""
import world

CASE = world.case(0x56B340, 285, 'IcewindCGameEffectRestoration', 'IcewindCGameEffectRestoration::sub_56B340', clean=True)

SETS = {
    'draw-0': {'seed': 16, 'set': {'arg0.m_effectID': 6}},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 960},
    'draw-5': {'seed': 430},
    'draw-6': {'seed': 0, 'set': {'arg0.m_effectID': 10}},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
