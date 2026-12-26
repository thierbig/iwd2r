"""0x4C1920 CPersistantEffect84C4A4::AIUpdate, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x4C1920, 90, 'CPersistantEffect84C4A4', 'CPersistantEffect84C4A4::AIUpdate', clean=True)

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
