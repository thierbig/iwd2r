"""0x545BC0 CRuleTables::GetFeatDescription, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x545BC0, 209, 'CRuleTables', 'CRuleTables::GetFeatDescription', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
