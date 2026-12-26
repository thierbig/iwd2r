"""0x5421F0 CRuleTables::GetClassSuffixStringRef, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x5421F0, 84, 'CRuleTables', 'CRuleTables::GetClassSuffixStringRef')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 26},
    'draw-5': {'seed': 33},
    'draw-6': {'seed': 460},
    'draw-7': {'seed': 0, 'set': {'arg0': 10}},
    'draw-8': {'seed': 3},
    'draw-9': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
