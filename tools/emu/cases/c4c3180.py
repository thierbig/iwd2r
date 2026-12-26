"""0x4C3180 CPersistantEffect84C484::~CPersistantEffect84C484, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x4C3180, 248, 'CPersistantEffect84C484', 'CPersistantEffect84C484::~CPersistantEffect84C484', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
