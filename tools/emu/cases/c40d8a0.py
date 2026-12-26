"""0x40D8A0 CAIObjectType::sub_40D8A0, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
"""
import world

CASE = world.case(0x40D8A0, 87, 'CAIObjectType', 'CAIObjectType::sub_40D8A0', clean=True)

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
