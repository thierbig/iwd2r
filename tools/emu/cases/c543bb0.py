"""0x543BB0 CRuleTables::GetStartRotation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x543BB0, 208, 'CRuleTables', 'CRuleTables::GetStartRotation')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
