"""0x535320 CProjectile84E940::CProjectile84E940, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 39 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x535320, 883, 'CProjectile84E940', 'CProjectile84E940::CProjectile84E940')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 29},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
