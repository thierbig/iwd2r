"""0x544D20 CRuleTables::IsValidSubRace, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x544D20, 112, 'CRuleTables', 'CRuleTables::IsValidSubRace')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 6, 'set': {'arg1': 1}},
    'draw-2': {'seed': 3, 'set': {'arg1': 0, 'arg0': 3}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 33, 'set': {'arg1': 2, 'arg0': 1}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
