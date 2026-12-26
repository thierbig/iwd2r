"""0x40CC40 CAIObjectType::Equal, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x40CC40, 89, 'CAIObjectType', 'CAIObjectType::Equal', clean=True)

SETS = {
    'draw-0': {'seed': 434},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
