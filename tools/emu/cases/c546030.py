"""0x546030 CRuleTables::GetClassAbilityTable, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 22 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x546030, 317, 'CRuleTables', 'CRuleTables::GetClassAbilityTable', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 3}},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 5},
    'draw-7': {'seed': 6},
    'draw-8': {'seed': 8},
    'draw-9': {'seed': 24},
    'draw-10': {'seed': 26},
    'draw-11': {'seed': 1, 'set': {'arg0': 5}},
    'draw-12': {'seed': 33, 'set': {'arg1': 65535}},
    'draw-13': {'seed': 10},
    'draw-14': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
