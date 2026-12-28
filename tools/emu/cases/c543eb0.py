"""0x543EB0 CRuleTables::GetClassStringLower, in a made-up world (tools/emu/world.py).

22 sets, found by the search in that module; they reach 52 of the 53
basic blocks of the original.
"""
import world

CASE = world.case(0x543EB0, 578, 'CRuleTables', 'CRuleTables::GetClassStringLower', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3, 'set': {'arg1': 4097}},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 2, 'set': {'arg1': 64}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 3},
    'draw-7': {'seed': 6},
    'draw-8': {'seed': 8},
    'draw-9': {'seed': 17},
    'draw-10': {'seed': 26},
    'draw-11': {'seed': 33},
    'draw-12': {'seed': 3, 'set': {'arg1': 279}},
    'draw-13': {'seed': 6, 'set': {'arg0': 11}},
    'draw-14': {'seed': 6, 'set': {'arg0': 5}},
    'draw-15': {'seed': 17, 'set': {'arg1': 16384}},
    'draw-16': {'seed': 3, 'set': {'arg0': 129, 'arg1': 512}},
    'draw-17': {'seed': 15, 'set': {'arg1': 1024}},
    'draw-18': {'seed': 33, 'set': {'arg0': 10}},
    'draw-19': {'seed': 1},
    'draw-20': {'seed': 10},
    # 0x54405e = jump-table idx7 (nClass-1 == 7): the RANGER arm
    # (mov esi,0x1c20 = 7200). The 21 sets never draw nClass == 8.
    'draw-21': {'seed': 3, 'set': {'arg0': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
