"""0x4C1C00 CPersistantEffect84C4B4::ApplyEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 52
basic blocks of the original.
"""
import world

CASE = world.case(0x4C1C00, 775, 'CPersistantEffect84C4B4', 'CPersistantEffect84C4B4::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
