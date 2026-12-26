"""0x4C2890 CPersistantEffect84C494::ApplyEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x4C2890, 245, 'CPersistantEffect84C494', 'CPersistantEffect84C494::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
