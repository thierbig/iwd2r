"""0x541940 CRuleTables::GetRaceString, in a made-up world (tools/emu/world.py).

24 sets, found by the search in that module; they reach 56 of the 63
basic blocks of the original.
"""
import world

CASE = world.case(0x541940, 700, 'CRuleTables', 'CRuleTables::GetRaceString')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 26, 'set': {'arg1': 2}},
    'draw-2': {'seed': 0, 'set': {'arg0': 5, 'arg1': 2}},
    'draw-3': {'seed': 6, 'set': {'arg1': 1}},
    'draw-4': {'seed': 0, 'set': {'arg0': 2}},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 6, 'set': {'arg0': 3}},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 6},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 10},
    'draw-11': {'seed': 26},
    'draw-12': {'seed': 0, 'set': {'arg0': 5}},
    'draw-13': {'seed': 10, 'set': {'arg1': 2}},
    'draw-14': {'seed': 1, 'set': {'arg1': 1, 'arg0': 1}},
    'draw-15': {'seed': 3, 'set': {'arg0': 2}},
    'draw-16': {'seed': 0, 'set': {'arg0': 5, 'arg1': 0}},
    'draw-17': {'seed': 0},
    'draw-18': {'seed': 3, 'set': {'arg0': 3}},
    'draw-19': {'seed': 3, 'set': {'arg0': 6}},
    'draw-20': {'seed': 26, 'set': {'arg1': 3}},
    'draw-21': {'seed': 0, 'set': {'arg0': 5, 'arg1': 7}},
    'draw-22': {'seed': 2},
    'draw-23': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
