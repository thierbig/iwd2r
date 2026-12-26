"""0x40D730 CAIObjectType::GetEnemyOf, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
"""
import world

CASE = world.case(0x40D730, 173, 'CAIObjectType', 'CAIObjectType::GetEnemyOf', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
