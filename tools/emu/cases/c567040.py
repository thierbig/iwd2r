"""0x567040 IcewindCGameEffectJackalwereGaze::ApplyEffect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x567040, 490, 'IcewindCGameEffectJackalwereGaze', 'IcewindCGameEffectJackalwereGaze::ApplyEffect')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 26},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
