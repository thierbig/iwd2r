"""0x5449F0 CRuleTables::GetWholenessOfBodyAmount, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x5449F0, 43, 'CRuleTables', 'CRuleTables::GetWholenessOfBodyAmount')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 25},
    'draw-3': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
