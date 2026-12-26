"""0x543A90 CRuleTables::GetStartPoint, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x543A90, 283, 'CRuleTables', 'CRuleTables::GetStartPoint')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
