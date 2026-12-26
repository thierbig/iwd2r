"""0x4C27F0 CPersistantEffect84C420::Copy, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x4C27F0, 153, 'CPersistantEffect84C420', 'CPersistantEffect84C420::Copy', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
