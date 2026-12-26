"""0x542F20 CRuleTables::GetHPCONBonusTotal, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x542F20, 122, 'CRuleTables', 'CRuleTables::GetHPCONBonusTotal')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
