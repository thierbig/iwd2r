"""0x565E50 IcewindCGameEffectAnimalRage::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x565E50, 544, 'IcewindCGameEffectAnimalRage', 'IcewindCGameEffectAnimalRage::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
