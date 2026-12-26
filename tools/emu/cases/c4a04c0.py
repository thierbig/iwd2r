"""0x4A04C0 IcewindCGameEffectHarpyWail::IcewindCGameEffectHarpyWail, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
"""
import world

CASE = world.case(0x4A04C0, 49, 'IcewindCGameEffectHarpyWail', 'IcewindCGameEffectHarpyWail::IcewindCGameEffectHarpyWail', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
