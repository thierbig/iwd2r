"""0x5429B0 CRuleTables::GetSavingThrow, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x5429B0, 216, 'CRuleTables', 'CRuleTables::GetSavingThrow')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 582},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
