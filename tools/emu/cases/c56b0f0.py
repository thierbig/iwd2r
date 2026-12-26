"""0x56B0F0 IcewindCGameEffectTensersTransformation::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x56B0F0, 290, 'IcewindCGameEffectTensersTransformation', 'IcewindCGameEffectTensersTransformation::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
