"""0x545A90 CRuleTables::GetFeatName, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x545A90, 209, 'CRuleTables', 'CRuleTables::GetFeatName', clean=True)

SETS = {
    'draw-0': {'seed': 24},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 31},
    'as it was before the fix, 1': {'seed': 0},
    'as it was before the fix, 2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
